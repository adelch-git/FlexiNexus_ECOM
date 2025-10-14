{{/*
Expand the name of the chart.
*/}}
{{- define "flexinexus.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Create a default fully qualified app name.
We truncate at 63 chars because some Kubernetes name fields are limited to this (by the DNS naming spec).
If release name contains chart name it will be used as a full name.
*/}}
{{- define "flexinexus.fullname" -}}
{{- if .Values.fullnameOverride }}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- $name := default .Chart.Name .Values.nameOverride }}
{{- if contains $name .Release.Name }}
{{- .Release.Name | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" }}
{{- end }}
{{- end }}
{{- end }}

{{/*
Create chart name and version as used by the chart label.
*/}}
{{- define "flexinexus.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Common labels
*/}}
{{- define "flexinexus.labels" -}}
helm.sh/chart: {{ include "flexinexus.chart" . }}
{{ include "flexinexus.selectorLabels" . }}
{{- if .Chart.AppVersion }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
app.kubernetes.io/part-of: flexinexus-platform
{{- end }}

{{/*
Selector labels
*/}}
{{- define "flexinexus.selectorLabels" -}}
app.kubernetes.io/name: {{ include "flexinexus.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{/*
Create the name of the service account to use
*/}}
{{- define "flexinexus.serviceAccountName" -}}
{{- if .Values.backend.serviceAccount.create }}
{{- default (include "flexinexus.fullname" .) .Values.backend.serviceAccount.name }}
{{- else }}
{{- default "default" .Values.backend.serviceAccount.name }}
{{- end }}
{{- end }}

{{/*
Redis fullname
*/}}
{{- define "flexinexus.redis.fullname" -}}
{{- printf "%s-redis" (include "flexinexus.fullname" .) }}
{{- end }}

{{/*
Create the Redis auth secret name
*/}}
{{- define "flexinexus.redis.secretName" -}}
{{- if .Values.redis.auth.existingSecret }}
{{- .Values.redis.auth.existingSecret }}
{{- else }}
{{- include "flexinexus.redis.fullname" . }}
{{- end }}
{{- end }}

{{/*
Create the Redis auth secret key
*/}}
{{- define "flexinexus.redis.secretPasswordKey" -}}
{{- if .Values.redis.auth.existingSecretPasswordKey }}
{{- .Values.redis.auth.existingSecretPasswordKey }}
{{- else }}
{{- "redis-password" }}
{{- end }}
{{- end }}

{{/*
Return Redis password
*/}}
{{- define "flexinexus.redis.password" -}}
{{- if .Values.redis.auth.password }}
{{- .Values.redis.auth.password }}
{{- else }}
{{- randAlphaNum 10 }}
{{- end }}
{{- end }}

{{/*
Generate certificates secret name
*/}}
{{- define "flexinexus.tlsSecretName" -}}
{{- printf "%s-tls" (include "flexinexus.fullname" .) }}
{{- end }}

{{/*
Validate required values
*/}}
{{- define "flexinexus.validateValues" -}}
{{- if and .Values.backend.ingress.enabled (not .Values.backend.ingress.hosts) }}
{{- fail "ERROR: You must specify at least one host when enabling ingress" }}
{{- end }}
{{- if and .Values.redis.enabled .Values.redis.auth.enabled (not .Values.redis.auth.password) }}
{{- fail "ERROR: You must specify a Redis password when authentication is enabled" }}
{{- end }}
{{- end }}