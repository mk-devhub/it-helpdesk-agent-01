output "cloud_run_url" {
  description = "Public URL of the deployed Cloud Run A2A agent service"
  value       = google_cloud_run_v2_service.agent_service.uri
}

output "agent_card_url" {
  description = "A2A Protocol Agent Card URL"
  value       = "${google_cloud_run_v2_service.agent_service.uri}/.well-known/agent-card.json"
}

output "artifact_registry_repo" {
  description = "Artifact Registry Docker repository"
  value       = google_artifact_registry_repository.agent_repo.name
}
