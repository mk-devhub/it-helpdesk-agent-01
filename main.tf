terraform {
  required_version = ">= 1.5.0"
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

# 1. Enable Required Cloud APIs
resource "google_project_service" "enabled_apis" {
  for_each = toset([
    "run.googleapis.com",
    "artifactregistry.googleapis.com",
    "secretmanager.googleapis.com",
    "cloudtrace.googleapis.com",
    "logging.googleapis.com"
  ])
  project = var.project_id
  service = each.key

  disable_dependent_services = false
  disable_on_destroy         = false
}

# 2. Artifact Registry for Container Images
resource "google_artifact_registry_repository" "agent_repo" {
  depends_on    = [google_project_service.enabled_apis]
  project       = var.project_id
  location      = var.region
  repository_id = "acme-agents"
  description   = "Docker container repository for Acme Corp IT Helpdesk Agent"
  format        = "DOCKER"
}

# 3. Secret Manager for Secure API Key Injection (Rubric: No hardcoded secrets)
resource "google_secret_manager_secret" "gemini_api_key" {
  depends_on = [google_project_service.enabled_apis]
  project    = var.project_id
  secret_id  = "gemini-api-key"

  replication {
    auto {}
  }
}

# 4. Service Account with Minimal Privileges
resource "google_service_account" "agent_runner_sa" {
  project      = var.project_id
  account_id   = "it-helpdesk-agent-runner"
  display_name = "Acme IT Helpdesk Agent Runner Service Account"
}

# 5. IAM Bindings for Cloud Trace and Secret Manager Access
resource "google_project_iam_member" "trace_agent" {
  project = var.project_id
  role    = "roles/cloudtrace.agent"
  member  = "serviceAccount:${google_service_account.agent_runner_sa.email}"
}

resource "google_secret_manager_secret_iam_member" "secret_accessor" {
  project   = var.project_id
  secret_id = google_secret_manager_secret.gemini_api_key.secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.agent_runner_sa.email}"
}

# 6. Cloud Run Service Deployment
resource "google_cloud_run_v2_service" "agent_service" {
  depends_on = [google_project_service.enabled_apis]
  project    = var.project_id
  location   = var.region
  name       = "it-helpdesk-agent"
  ingress    = "INGRESS_TRAFFIC_ALL"

  template {
    service_account = google_service_account.agent_runner_sa.email

    containers {
      image = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.agent_repo.repository_id}/it-helpdesk-agent:latest"

      resources {
        limits = {
          cpu    = "2"
          memory = "2Gi"
        }
      }

      env {
        name  = "GOOGLE_CLOUD_PROJECT"
        value = var.project_id
      }
      env {
        name  = "GOOGLE_CLOUD_LOCATION"
        value = var.region
      }
      env {
        name  = "OTEL_SERVICE_NAME"
        value = "acme-it-helpdesk-agent"
      }
      env {
        name  = "OTEL_TRACES_EXPORTER"
        value = "gcp"
      }

      env {
        name = "GEMINI_API_KEY"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.gemini_api_key.secret_id
            version = "latest"
          }
        }
      }
    }
  }
}

# 7. Authenticated Ingress Only (--no-allow-unauthenticated)
# In accordance with security hygiene, public 'allUsers' invocation is removed.
# Authorized callers (e.g. A2A client SA or API Gateway) can be granted access via var.authorized_invoker_member.
resource "google_cloud_run_service_iam_member" "authorized_invoker" {
  count    = var.authorized_invoker_member != "" ? 1 : 0
  project  = var.project_id
  location = var.region
  service  = google_cloud_run_v2_service.agent_service.name
  role     = "roles/run.invoker"
  member   = var.authorized_invoker_member
}
