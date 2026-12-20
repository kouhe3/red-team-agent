CC ?= cc
CFLAGS ?= -O2 -Wall

all: build/patch build/avguard.dll

build/patch: src/patch.c
	$(CC) $(CFLAGS) -o $@ $<

build/avguard.dll: src/probe.c
	$(CC) $(CFLAGS) -shared -fPIC -o $@ $<

clean:
	rm -rf build