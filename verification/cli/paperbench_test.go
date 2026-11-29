package client

// Scratch-copy-only measurement for the paper: decryption of an exact
// 100 MiB padded stream through format.OpenBlob, directly and wrapped in
// client.Read's stallReader. Not part of the nullbin-cli repository.

import (
	"bytes"
	"context"
	"fmt"
	"io"
	"os"
	"runtime"
	"sort"
	"testing"
	"time"

	nbcrypto "github.com/Nulliance/nullbin-cli/crypto"
	"github.com/Nulliance/nullbin-cli/format"
)

func TestPaperDecryptBench(t *testing.T) {
	if os.Getenv("PAPER_BENCH") == "" {
		t.Skip("set PAPER_BENCH=1")
	}
	const target = 100 << 20
	key := bytes.Repeat([]byte{7}, 32)
	name, mime := "x.bin", "application/octet-stream"
	meta := func(n int64) format.PasteMeta {
		return format.PasteMeta{Type: "file", Filename: &name, Mime: &mime, Size: n}
	}
	size := int64(target - 200)
	for {
		m, err := format.EncodeMeta(meta(size))
		if err != nil {
			t.Fatal(err)
		}
		n := int64(4+len(m)) + size
		if n == target {
			break
		}
		size += target - n
	}
	salt := bytes.Repeat([]byte{9}, 16)
	var ad []time.Duration
	for i := 0; i < 6; i++ {
		start := time.Now()
		if _, err := nbcrypto.DeriveMasterKey(key, []byte("correct horse battery"), salt); err != nil {
			t.Fatal(err)
		}
		if i > 0 {
			ad = append(ad, time.Since(start))
		}
	}
	sort.Slice(ad, func(i, j int) bool { return ad[i] < ad[j] })
	fmt.Printf("argon2id: %.1f ms (median of 5)\n", float64(ad[2].Microseconds())/1000)

	prefix, _ := format.BuildPrefix(false, make([]byte, 16))
	streamKey, _ := nbcrypto.DeriveStreamKey(key)
	plain := bytes.Repeat([]byte{0xAB}, int(size))
	var enc []time.Duration
	var blob []byte
	for i := 0; i < 6; i++ {
		sk := append([]byte(nil), streamKey...)
		start := time.Now()
		r, total, err := format.NewV2EncryptReader(sk, prefix, meta(size), bytes.NewReader(plain))
		if err != nil {
			t.Fatal(err)
		}
		var buf bytes.Buffer
		buf.Grow(int(total))
		io.Copy(&buf, r)
		if i > 0 {
			enc = append(enc, time.Since(start))
		}
		blob = buf.Bytes()
	}
	sort.Slice(enc, func(i, j int) bool { return enc[i] < enc[j] })
	fmt.Printf("encrypt: %.1f MiB/s (median of 5), blob %d B\n", 100/enc[2].Seconds(), len(blob))

	measure := func(label string, wrap func(io.Reader) io.Reader) {
		var times []time.Duration
		var allocs []uint64
		for i := 0; i < 6; i++ {
			runtime.GC()
			var before, after runtime.MemStats
			runtime.ReadMemStats(&before)
			start := time.Now()
			o, err := format.OpenBlob(wrap(bytes.NewReader(blob)), key, nil)
			if err != nil {
				t.Fatal(err)
			}
			n, err := io.Copy(io.Discard, o.File)
			if err != nil || n != size {
				t.Fatal(n, err)
			}
			o.Close()
			el := time.Since(start)
			runtime.ReadMemStats(&after)
			if i > 0 {
				times = append(times, el)
				allocs = append(allocs, after.TotalAlloc-before.TotalAlloc)
			}
		}
		sort.Slice(times, func(i, j int) bool { return times[i] < times[j] })
		sort.Slice(allocs, func(i, j int) bool { return allocs[i] < allocs[j] })
		fmt.Printf("%s: %.1f MiB/s, %.1f MiB allocated (medians of 5)\n", label,
			100/times[2].Seconds(), float64(allocs[2])/(1<<20))
	}
	measure("direct", func(r io.Reader) io.Reader { return r })
	measure("stallReader", func(r io.Reader) io.Reader {
		return newStallReader(context.Background(), io.NopCloser(r), defaultStallTimeout)
	})
}
