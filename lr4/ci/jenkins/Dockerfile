FROM jenkins/jenkins:lts
USER root
RUN apt-get update && apt-get install -y --no-install-recommends docker-cli curl \
    && rm -rf /var/lib/apt/lists/*
USER jenkins
ENV JAVA_OPTS="-Djenkins.install.runSetupWizard=false" \
    CASC_JENKINS_CONFIG=/var/jenkins_home/casc.yaml
RUN jenkins-plugin-cli --plugins gitea workflow-aggregator git configuration-as-code credentials
COPY casc.yaml /var/jenkins_home/casc.yaml
