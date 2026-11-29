def M(R,d): return 50*((R-1)//d)+min(((R-1)%d)+1,50)
for N in [2,3,5,8,10,12,15,18,20]:
    S=3*N-1; K=(N*N+N-2)//2; Ob=5*N-1; Os=(N*N+9*N-4)//2; Osp=N*N+4*N-3
    print(N,S,K,Osp, M(1000-Ob,51), M(1000-Os,51), M(1000-Osp,50+N), "burst-after-spaced", M(1000-Osp,51))
