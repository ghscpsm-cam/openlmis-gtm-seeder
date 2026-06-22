# ── Etapa 1: obtener el fuente del motor oficial en el commit fijado (necesita git) ──
FROM alpine/git AS source
ARG SEED_REPO=https://github.com/OpenLMIS/openlmis-refdata-seed.git
ARG SEED_COMMIT=14730436363895c638071a16aed8fa53e7097519
WORKDIR /src
RUN git clone "${SEED_REPO}" . && git checkout "${SEED_COMMIT}"

# ── Etapa 2: compilar el jar con la imagen builder oficial (Gradle 4.10 + JDK 8) ──
# El proyecto usa Spring Boot 1.5.1 (configuración `runtime`), incompatible con Gradle 7+.
# openlmis/dev:5.2 es el builder oficial; trae el Gradle/JDK correctos.
FROM openlmis/dev:5.2 AS jarbuild
ENV GRADLE_OPTS=-Dorg.gradle.daemon=false
WORKDIR /build
COPY --from=source /src /build
RUN gradle clean assemble

# ── JRE 8 para el runtime: el motor es Spring Boot 1.5 (Spring 4.3 + CGLIB).
#     En Java 16+ CGLIB rompe (no "opens java.lang"). Java 8 lo corre nativo.
FROM eclipse-temurin:8-jre-jammy AS jre8

# ── Etapa 3: runtime con Node (wrapper) + JRE 8 (motor) en una sola imagen ──
FROM node:20-bookworm-slim
COPY --from=jre8 /opt/java/openjdk /opt/java/openjdk
ENV JAVA_HOME=/opt/java/openjdk
ENV PATH="${JAVA_HOME}/bin:${PATH}"
WORKDIR /app

COPY package*.json ./
RUN npm install --omit=dev

COPY src ./src
# Spring Boot 1.5 deja el jar ejecutable en build/libs (y el plano como *.jar.original).
COPY --from=jarbuild /build/build/libs/*.jar /app/engine/seed.jar

RUN mkdir -p /data/processed /data/rejected /data/logs /seed-data
ENTRYPOINT ["node", "/app/src/index.js"]
