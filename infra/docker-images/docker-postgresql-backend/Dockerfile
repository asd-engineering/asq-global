# syntax=docker/dockerfile:experimental
FROM postgres:11.7-alpine as downloads

#                   VERSION MGM

# Build arguments with defaults - can be overridden via docker-compose.yml
ARG VERSION_GEOS=3.8.0
ARG VERSION_GDAL=3.0.2
ARG VERSION_PROJ=6.2.1
ARG VERSION_POSTGIS=3.1.0alpha1
ARG VERSION_PG_CRON=1.2.0

# https://trac.osgeo.org/postgis/wiki/UsersWikiPostgreSQLPostGIS
ENV GEOS_VERSION=${VERSION_GEOS}
ENV GEOS_MD5 6fe3ad412a1162b2ed7c7ed52ed974c0
ENV GDAL_VERSION=${VERSION_GDAL}
ENV GDAL_MD5 8a31507806b26f070858558aaad42277
ENV PROJ_VERSION=${VERSION_PROJ}
ENV PROJ_MD5 9f874e227d221daf95f7858dc55dfa3e
ENV POSTGIS_VERSION=${VERSION_POSTGIS}
ENV POSTGIS_SHA256 a027358ffd691ddc32e6c9db3d9d4cfc030c95d0c3f172388cee4a60d7e7e270
ENV PG_CRON_VERSION=${VERSION_PG_CRON}
ENV PG_CRON_MD5 cfa4fef4f16ce2d148023a4d27161d98

#                   SETUP

    # phyiscal core count; ENV MAKEFLAGS -j$(cat ~/j_thread_count)
RUN export CORES=$(grep ^cpu\\scores /proc/cpuinfo | uniq |  awk '{print $4}') \
    && j_thread=$(echo "$CORES*1.5" | bc) \
    && echo ${j_thread:0:1} > /tmp/j_thread_count

#                  FETCH SOURCE (for proj, gdal, postgis, geos)
RUN set -ex \
    && apk add --no-cache --virtual .fetch-deps \
       ca-certificates \
       openssl \
       tar \
       curl \
    \
    && wget -O proj.tar.gz "https://download.osgeo.org/proj/proj-$PROJ_VERSION.tar.gz" \
    && echo "$PROJ_MD5 *proj.tar.gz" | md5sum -c - \
    && mkdir -p /usr/src/proj \
    && tar \
        --extract \
        --file proj.tar.gz \
        --directory /usr/src/proj \
        --strip-components 1 \
    && rm proj.tar.gz \
    \
    # && wget -O gdal.tar.gz "https://github.com/OSGeo/gdal/releases/download/v$GDAL_VERSION/gdal-$GDAL_VERSION.tar.gz" \
    # && echo "$GDAL_MD5 *gdal.tar.gz" | md5sum -c - \
    # && mkdir -p /usr/src/gdal \
    # && tar \
    #     --extract \
    #     --file gdal.tar.gz \
    #     --directory /usr/src/gdal \
    #     --strip-components 1 \
    # && rm gdal.tar.gz \
    # \ 
    && wget -O postgis.tar.gz "https://github.com/postgis/postgis/archive/$POSTGIS_VERSION.tar.gz" \
    && echo "$POSTGIS_SHA256 *postgis.tar.gz" | sha256sum -c - \
    && mkdir -p /usr/src/postgis \
    && tar \
        --extract \
        --file postgis.tar.gz \
        --directory /usr/src/postgis \
        --strip-components 1 \
    && rm postgis.tar.gz \
    \
    && wget -O geos.tar.bz2 "https://download.osgeo.org/geos/geos-$GEOS_VERSION.tar.bz2" \
    && echo "$GEOS_MD5 *geos.tar.bz2" | md5sum -c - \
    && mkdir -p /usr/src/geos \
    && tar \
        --extract \
        --bzip2 \
        --file geos.tar.bz2 \
        --directory /usr/src/geos \
        --strip-components 1 \
    && rm geos.tar.bz2 \
    \
    && wget -O pg_cron.tgz "https://github.com/citusdata/pg_cron/archive/v$PG_CRON_VERSION.tar.gz" \
    && echo "$PG_CRON_MD5 *pg_cron.tgz" | md5sum -c - \
    && mkdir -p /usr/src/pg_cron \
    && tar \
        --extract \
        --file pg_cron.tgz \
        --directory /usr/src/pg_cron \
        --strip-components 1 \
    && rm pg_cron.tgz \
    && apk del .fetch-deps

#                   GEOS

FROM postgres:11.7-alpine as geos

COPY --from=downloads /usr/src/geos /usr/src/geos
COPY --from=downloads /tmp/j_thread_count /tmp/j_thread_count

RUN set -ex \
    && apk add --no-cache --virtual .build-deps \
    g++ \
    make \
    \
    && cd /usr/src/geos \
    && ./configure \
        # Install directory
        --prefix=/opt/geos \
        --disable-static \
    && make -j$(cat /tmp/j_thread_count) install-strip \
    && rm -rf /usr/src/geos \
    && apk del .build-deps

#                   PROJ

FROM postgres:11.7-alpine as proj

COPY --from=downloads /usr/src/proj /usr/src/proj
COPY --from=downloads /tmp/j_thread_count /tmp/j_thread_count

RUN apk add --no-cache --virtual .build-deps \
        --repository http://dl-cdn.alpinelinux.org/alpine/edge/testing \
        --repository http://dl-cdn.alpinelinux.org/alpine/edge/community \
        sqlite-dev \
        sqlite \
        geos-dev \
        protobuf-c-dev \
        make \
        g++ \
    \
    && cd /usr/src/proj \
    && ./configure \
        --prefix=/opt/proj \
    && make -j$(cat /tmp/j_thread_count) \
    && make install \
    && rm -rf /usr/src/proj \
    && apk del .build-deps

#                   POSTGIS

FROM postgres:11.7-alpine as extensions

COPY --from=downloads /usr/src/postgis /usr/src/postgis
COPY --from=downloads /usr/src/pg_cron /usr/src/pg_cron
COPY --from=downloads /tmp/j_thread_count /tmp/j_thread_count
COPY --from=geos /opt/geos /opt/geos
COPY --from=proj /opt/proj /opt/proj

# configure: error: gdal-config not found. Use --without-raster or try --with-gdalconfig=<path to gdal-config>
RUN apk add --no-cache --virtual .postgis-build-deps \
    --repository http://dl-cdn.alpinelinux.org/alpine/edge/community \
    --repository http://dl-cdn.alpinelinux.org/alpine/edge/main \ 
    clang \
    clang-dev \ 
    gcc \
    g++ \
    llvm \
    make \
    autoconf \
    automake \
    libtool \
    libxml2-dev \
    json-c-dev \
    # sql lite error
    sqlite-dev \
    sqlite \
    gdal=3.0.3-r0 \
    \
    # && LIBRARY_PATH=$LIBRARY_PATH:/opt/lib \
    && cd /usr/src/postgis \
    && ./autogen.sh \
    # configure options taken from:
    # https://anonscm.debian.org/cgit/pkg-grass/postgis.git/tree/debian/rules?h=jessie
    && ./configure \
        --with-geosconfig=/opt/geos/bin/geos-config \
        --with-projdir=/opt/proj \
        # fixes gdal-config not found
        --without-raster \
    # Setting thread count here with -j arg
    && make -j$(cat ~/j_thread_count)\
    && make install  \
    && apk add --no-cache --virtual .postgis-rundeps \
        json-c \
        sqlite-libs \
    && apk add --no-cache --virtual .postgis-rundeps-edge \
        --repository http://dl-cdn.alpinelinux.org/alpine/edge/testing \    
        --repository http://dl-cdn.alpinelinux.org/alpine/edge/main \ 
        protobuf-c==1.3.2-r3 \
    && rm -rf /usr/src/postgis \
    && apk del .postgis-build-deps


# #                   GDAL

#     # add libcrypto from (edge:main) for gdal
# RUN apk add --no-cache --virtual .crypto-rundeps \
#         --repository http://dl-cdn.alpinelinux.org/alpine/edge/main \
#         libressl2.7-libcrypto \
#     \
#     # GDAL
#     && cd /usr/src/gdal \
#     && ./autogen.sh \
#     && ./configure \
#     && make -j$(cat ~/j_thread_count) \
#     && make install \
#     && rm -rf /usr/src/gdal

    
#                   PG_CRON

# Install PG_CRON from git
RUN apk update --no-cache \
    && apk add --no-cache --virtual .build-deps \
    build-base \ 
    llvm \
    clang \
    clang-dev \ 
    musl-dev \
    && cd /usr/src/pg_cron \
    && sed -i.bak -e 's/-Werror//g' Makefile \
    && sed -i.bak -e 's/-Wno-implicit-fallthrough//g' Makefile \
    && make && make install \
    && rm -rf /usr/src/pg_cron \
    && apk del .build-deps

#                   DEV extensions

# Build arguments with defaults
ARG VERSION_PG_QUALSTATS=1.0.9
ARG VERSION_PG_STAT_KCACHE=REL2_1_1
ARG VERSION_HYPOPG=1.1.3
ARG VERSION_PG_WAIT_SAMPLING=1.1.1
ARG VERSION_POWA_ARCHIVIST=4.0.0beta1

# Set as ENV for RUN commands
ENV VERSION_PG_QUALSTATS=${VERSION_PG_QUALSTATS}
ENV VERSION_PG_STAT_KCACHE=${VERSION_PG_STAT_KCACHE}
ENV VERSION_HYPOPG=${VERSION_HYPOPG}
ENV VERSION_PG_WAIT_SAMPLING=${VERSION_PG_WAIT_SAMPLING}
ENV VERSION_POWA_ARCHIVIST=${VERSION_POWA_ARCHIVIST}

# "shared_preload_libraries='pg_stat_statements,powa,pg_stat_kcache,pg_qualstats,pg_wait_sampling'"
RUN apk update --no-cache \
    && apk add --no-cache --virtual .extension-deps \
    --repository http://dl-cdn.alpinelinux.org/alpine/v3.10/main \
    make \
    gcc \
    musl-dev \
    clang-dev \
    llvm \
    libxml2-dev \
    \
    && wget https://github.com/powa-team/pg_qualstats/archive/$VERSION_PG_QUALSTATS.tar.gz -O pg_qualstats.tar.gz \
    && tar zxvf pg_qualstats.tar.gz \
    && (cd pg_qualstats-$VERSION_PG_QUALSTATS && make && make install) \
    && rm pg_qualstats.tar.gz \
    && rm pg_qualstats-$VERSION_PG_QUALSTATS -rf \
    \
    && wget https://github.com/powa-team/pg_stat_kcache/archive/$VERSION_PG_STAT_KCACHE.tar.gz -O pg_stat_kcache.tar.gz \
    && tar zxvf pg_stat_kcache.tar.gz \
    && (cd pg_stat_kcache-$VERSION_PG_STAT_KCACHE && make && make install) \
    && rm pg_stat_kcache.tar.gz \
    && rm pg_stat_kcache-$VERSION_PG_STAT_KCACHE -rf \
    \
    && wget https://github.com/postgrespro/pg_wait_sampling/archive/v$VERSION_PG_WAIT_SAMPLING.tar.gz -O pg_wait_sampling.tar.gz \
    && tar zxvf pg_wait_sampling.tar.gz \
    && (cd pg_wait_sampling-$VERSION_PG_WAIT_SAMPLING && make USE_PGXS=1 && make USE_PGXS=1 install) \
    && rm pg_wait_sampling.tar.gz \
    && rm pg_wait_sampling-$VERSION_PG_WAIT_SAMPLING -rf \
    \
    && wget https://github.com/HypoPG/hypopg/archive/$VERSION_HYPOPG.tar.gz -O hypopg.tar.gz \
    && tar zxvf hypopg.tar.gz \
    && (cd hypopg-$VERSION_HYPOPG && make && make install) \
    \
    && wget https://github.com/powa-team/powa-archivist/archive/$VERSION_POWA_ARCHIVIST.tar.gz -O powa.tar.gz \
    && mkdir /usr/src/powa \
    && tar \
        --extract \
        --file powa.tar.gz \
        --directory /usr/src/powa \
        --strip-components 1 \
    && rm powa.tar.gz \
    && (cd /usr/src/powa && make && make install) 

# run find -iname "*libjson-c.so.4*"

#                   FINAL

FROM postgres:11.7-alpine as final

COPY --from=geos /opt/geos/lib/libgeos-3.8.0.so /opt/geos/lib/libgeos-3.8.0.so
COPY --from=geos /opt/geos/lib/libgeos_c.so.1  /usr/lib/libgeos_c.so.1
COPY --from=proj /opt/proj/lib/libproj.so.15 /usr/lib/libproj.so.15
COPY --from=proj /opt/proj/share /opt/proj/share
COPY --from=extensions /usr/local/lib/postgresql /usr/local/lib/postgresql
COPY --from=extensions /usr/local/share/postgresql /usr/local/share/postgresql

# Runtime Dependencies
RUN apk add --no-cache --virtual .postgis-rundeps \
        json-c \
        sqlite-libs \
    && apk add --no-cache --virtual .postgis-rundeps-edge \
        --repository http://dl-cdn.alpinelinux.org/alpine/edge/testing \    
        --repository http://dl-cdn.alpinelinux.org/alpine/edge/main \ 
        protobuf-c==1.3.2-r3

#                   NOTES & CONFIG

# * Add the following line to postgresql.conf and restart PostgreSQL:
# *   shared_preload_libraries = 'pg_cron'

# Python experiment

# Build arguments with defaults - using versions from Alpine v3.10 that work with PG 11.7
# Note: 11.12 plpython3 is ABI-compatible with 11.7 server (same major version)
ARG VERSION_POSTGRESQL_PLPYTHON=11.12-r0
ARG VERSION_PYTHON3=3.7.10-r0
ARG VERSION_PYTHON3_DEV=3.7.10-r0

# Set as ENV for RUN commands
ENV VERSION_POSTGRESQL_PLPYTHON=${VERSION_POSTGRESQL_PLPYTHON}
ENV VERSION_PYTHON3=${VERSION_PYTHON3}
ENV VERSION_PYTHON3_DEV=${VERSION_PYTHON3_DEV}

RUN set -ex \
    && mv /etc/apk/repositories /etc/apk/repositories.bak \
    && echo "http://dl-cdn.alpinelinux.org/alpine/v3.10/main" > /etc/apk/repositories \
    && echo "http://dl-cdn.alpinelinux.org/alpine/v3.10/community" >> /etc/apk/repositories \
    && apk update --no-cache \
    && apk add --no-cache --virtual .plpython3-deps \
    postgresql-plpython3==$VERSION_POSTGRESQL_PLPYTHON \
    python3==$VERSION_PYTHON3 \
    && mv /etc/apk/repositories.bak /etc/apk/repositories \
    && ln -s /usr/lib/postgresql/plpython3.so /usr/local/lib/postgresql/plpython3.so \
    && ln -s /usr/share/postgresql/extension/plpython3u.control /usr/local/share/postgresql/extension/plpython3u.control \
    && ln -s /usr/share/postgresql/extension/plpython3u--1.0.sql /usr/local/share/postgresql/extension/plpython3u--1.0.sql \
    && ln -s /usr/share/postgresql/extension/plpython3u--unpackaged--1.0.sql /usr/local/share/postgresql/extension/plpython3u--unpackaged--1.0.sql

# Need this for zmq
RUN apk add libzmq

# GCC layer
RUN apk add --no-cache --virtual .build-deps --repository http://dl-cdn.alpinelinux.org/alpine/v3.10/main \
    gcc \
    python3-dev==$VERSION_PYTHON3_DEV \
    build-base \
    zeromq-dev \
    musl-dev \
    && pip3 install --no-cache-dir pyzmq==19.0.0 \
    && apk del --no-cache .build-deps

# Default configuration
COPY postgresql.conf.sample ./usr/local/share/postgresql/
COPY postgresql.conf.sample ./usr/share/postgresql/

# Initialization
COPY ./initdb-postgis.sh /docker-entrypoint-initdb.d/postgis.sh

# Sources
# https://github.com/appropriate/docker-postgis/blob/master/11-2.5/alpine/Dockerfile
# https://powa.readthedocs.io/en/latest/quickstart.html#powa-archivist-from-the-sources
