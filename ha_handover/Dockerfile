FROM ghcr.io/home-assistant/base-python:3.13-alpine3.22

ENV LANG=C.UTF-8 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/app

# WeasyPrint needs Pango for the PDF. The Noto fonts cover most languages.
RUN apk add --no-cache pango font-dejavu font-noto tzdata

COPY requirements.txt /tmp/
RUN pip install --no-cache-dir -r /tmp/requirements.txt

COPY handover /app/handover
COPY run.sh /run.sh
RUN chmod a+x /run.sh

ARG BUILD_ARCH BUILD_VERSION
LABEL io.hass.type="app" io.hass.arch="${BUILD_ARCH}" io.hass.version="${BUILD_VERSION}"

CMD [ "/run.sh" ]
