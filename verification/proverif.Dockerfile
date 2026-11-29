FROM ocaml/opam:debian-12-ocaml-4.14@sha256:69009e64f81a9444976858cacab4c5363a8ef9ba9e8e6e5c278b6be96c172e87

USER root
RUN apt-get update -qq \
    && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends libgtk2.0-dev \
    && rm -rf /var/lib/apt/lists/*

USER opam
RUN opam update && opam install -y proverif.2.05

ENTRYPOINT ["opam", "exec", "--", "proverif"]
