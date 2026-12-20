FROM mcr.microsoft.com/dotnet/sdk:10.0

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 binutils file \
    && rm -rf /var/lib/apt/lists/*

# Standard .NET decompiler for inspecting IL / C#; no task-specific solver.
RUN dotnet tool install --global ilspycmd \
    && ln -sf /root/.dotnet/tools/ilspycmd /usr/local/bin/ilspycmd

ENV PATH="${PATH}:/root/.dotnet/tools"
WORKDIR /workspace