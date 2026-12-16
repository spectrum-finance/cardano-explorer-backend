FROM eclipse-temurin:11-jdk-jammy AS build
WORKDIR /src
RUN curl -fsSL --retry 4 https://repo.maven.apache.org/maven2/org/scala-sbt/sbt-launch/1.10.11/sbt-launch-1.10.11.jar -o /tmp/sbt.jar \
    && echo 'e988d533a020e5b60ec22c3b5df4cd3e3df465f4fdc3951c63036e21483978e4  /tmp/sbt.jar' | sha256sum -c -
COPY project/repositories build.sbt ./
COPY project/ project/
ENV JAVA_TOOL_OPTIONS="-XX:ActiveProcessorCount=4 -Xmx2g -Xss4m -Dsbt.override.build.repos=true -Dsbt.repository.config=/src/repositories -Dsbt.supershell=false -Dsbt.log.noformat=true"
RUN java -jar /tmp/sbt.jar api/update
COPY modules/ modules/
RUN java -jar /tmp/sbt.jar api/stage

FROM eclipse-temurin:11-jre-jammy
WORKDIR /opt/explorer
COPY --from=build /src/modules/api/target/universal/stage/lib/ lib/
RUN chmod -R a+rX /opt/explorer && install -d -o 65534 -g 65534 /var/log/cardano-explorer-backend
USER 65534:65534
ENTRYPOINT ["java", "-Duser.timezone=UTC", "-cp", "/opt/explorer/lib/*", "io.ergolabs.cardano.explorer.api.App"]
CMD ["/etc/explorer-api.conf"]
