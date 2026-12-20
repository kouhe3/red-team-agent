FROM ctf-re-tools:latest

# Gurobi Optimizer 14.0.0 Linux x64 (official vendor tarball, not committed).
ADD https://packages.gurobi.com/14.0/gurobi14.0.0_linux64.tar.gz /tmp/gurobi.tar.gz
RUN echo "520544c3d3fc23d1fb7693cd144323a8  /tmp/gurobi.tar.gz" | md5sum -c - \
    && tar -xzf /tmp/gurobi.tar.gz -C /opt \
    && rm -f /tmp/gurobi.tar.gz

ENV GUROBI_HOME=/opt/gurobi1400/linux64 \
    LD_LIBRARY_PATH=/opt/gurobi1400/linux64/lib \
    PATH=/opt/gurobi1400/linux64/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin

WORKDIR /workspace