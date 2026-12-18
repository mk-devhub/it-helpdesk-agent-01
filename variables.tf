variable "project_id" {
  description = "Google Cloud Project ID"
  type        = string
  default     = "your-gcp-project-id"
}

variable "region" {
  description = "Google Cloud Region for deployment"
  type        = string
  default     = "us-central1"
}

variable "authorized_invoker_member" {
  description = "IAM member authorized to invoke the Cloud Run service (e.g., serviceAccount:caller@your-gcp-project-id.iam.gserviceaccount.com). Leaves service authenticated-only."
  type        = string
  default     = ""
}
