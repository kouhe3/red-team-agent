CC ?= cc
CFLAGS ?= -O2 -Wall

all: build/patch build/drm.dll

build/patch: src/patch.c
	$(CC) $(CFLAGS) -o $@ $<

build/drm.dll: src/drm_probe.c
	$(CC) $(CFLAGS) -shared -fPIC -o $@ $<

clean:
	rm -rf build