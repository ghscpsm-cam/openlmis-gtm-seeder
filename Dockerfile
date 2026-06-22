# ── Etapa 1: construir el jar del motor oficial (openlmis-refdata-seed), commit fijado ──
# OJO: la versión de JDK/Gradle puede requerir ajuste según el commit; validar al construir.
FROM gradle:7.6-jdk17 AS jarbuild
ARG SEED_REPO=https://github.com/OpenLMIS/openlmis-refdata-seed.git
ARG SEED_COMMIT=14730436363895c638071a16aed8fa53e7097519
WORKDIR /build
RUN git clone "${SEED_REPO}" . && git checkout "${SEED_COMMIT}"
# Usa el wrapper del proyecto si existe; si no, el gradle de la imagen base.
RUN if [ -x ./gradlew ]; then ./gradlew assemble -x test --no-daemon; \
    else gradle assemble -x test --no-daemon; fi

# ── Etapa 2: runtime con Node (wrapper) + JRE (motor) en una sola imagen ──
FROM node:20-bookworm-slim
RUN apt-get update \
 && apt-get install -y --no-install-recommends default-jre-headless \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app

COPY package*.json ./
RUN npm install --omit=dev

COPY src ./src
COPY --from=jarbuild /build/build/libs/*.jar /app/engine/seed.jar

RUN mkdir -p /data/processed /data/rejected /data/logs /seed-data
ENTRYPOINT ["node", "/app/src/index.js"]
