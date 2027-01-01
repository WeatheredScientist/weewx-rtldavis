# SPDX-License-Identifier: GPL-3.0-or-later
# rtl_433 for a listen on 433 MHz with the RTL-SDR Blog V4L. Not part of the weewx-rtldavis image and
# not published: ops/listen_433.sh runs it on the Pi, which has one dongle for both jobs.
# rtl_433 25.12 is linked against librtlsdr 2.0.3, the first release that can tune the V4L. The
# distribution's 2.0.2 opens the stick and receives nothing.
#
#     docker build --platform linux/arm64 -t rtl433-listen:25.12 ops/rtl433
FROM debian:13-slim AS build
ARG LIBRTLSDR_COMMIT=797f8143266d983c56d8f35d2d442527529dd8a5
ARG LIBRTLSDR_SHA256=79ec37cf720277f1f69e167b776ad40d7c5ed6b6f643e265bbd74b5aca5578f8
ARG RTL433_COMMIT=ea7d504877df751a202432d47dbb0c425ab0a93c
ARG RTL433_SHA256=2a0953c40bacbccfb81273fb0e745fb6403d2b96b6f521b3e39cdf5ce6551727
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential ca-certificates cmake curl libusb-1.0-0-dev pkg-config
RUN curl -fsSL --retry 6 -o /tmp/librtlsdr.tgz \
      "https://github.com/steve-m/librtlsdr/archive/${LIBRTLSDR_COMMIT}.tar.gz" && \
    echo "${LIBRTLSDR_SHA256}  /tmp/librtlsdr.tgz" | sha256sum -c - && \
    mkdir -p /tmp/librtlsdr && tar zxf /tmp/librtlsdr.tgz -C /tmp/librtlsdr --strip-components=1 && \
    mkdir -p /tmp/librtlsdr/build && cd /tmp/librtlsdr/build && \
    cmake .. -DINSTALL_UDEV_RULES=OFF -DDETACH_KERNEL_DRIVER=ON -DENABLE_ZEROCOPY=OFF && \
    make -j4 && make install && ldconfig && \
    test -f /usr/local/lib/librtlsdr.so.2.0.3 && grep -q "Blog V4L" /usr/local/lib/librtlsdr.so.2.0.3
RUN curl -fsSL --retry 6 -o /tmp/rtl433.tgz \
      "https://github.com/merbanan/rtl_433/archive/${RTL433_COMMIT}.tar.gz" && \
    echo "${RTL433_SHA256}  /tmp/rtl433.tgz" | sha256sum -c - && \
    mkdir -p /tmp/rtl_433 && tar zxf /tmp/rtl433.tgz -C /tmp/rtl_433 --strip-components=1 && \
    mkdir -p /tmp/rtl_433/build && cd /tmp/rtl_433/build && \
    cmake .. -DCMAKE_BUILD_TYPE=Release -DENABLE_RTLSDR=ON -DENABLE_SOAPYSDR=OFF -DENABLE_OPENSSL=OFF && \
    make -j4 && make install

FROM debian:13-slim
RUN apt-get update && apt-get install -y --no-install-recommends libusb-1.0-0 && \
    rm -rf /var/lib/apt/lists/*
COPY --from=build /usr/local/lib/librtlsdr.so* /usr/local/lib/
COPY --from=build /usr/local/bin/rtl_433 /usr/local/bin/rtl_433
RUN ldconfig && ldd /usr/local/bin/rtl_433 | grep -q '/usr/local/lib/librtlsdr' && rtl_433 -V
ENTRYPOINT ["rtl_433"]
