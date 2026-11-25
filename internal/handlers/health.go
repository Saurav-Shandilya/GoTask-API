package handlers

import (
	"encoding/json"
	"log/slog"
	"net/http"
)

// HealthResponse defines the payload returned by GET /health.
type HealthResponse struct {
	Status      string `json:"status"`
	Application string `json:"application"`
	Version     string `json:"version"`
}

// ErrorResponse defines a standard JSON error payload.
type ErrorResponse struct {
	Error string `json:"error"`
}

// HealthHandler serves the application health endpoint.
type HealthHandler struct {
	appName    string
	appVersion string
	logger     *slog.Logger
}

// NewHealthHandler creates a new HealthHandler.
func NewHealthHandler(appName, appVersion string, logger *slog.Logger) *HealthHandler {
	return &HealthHandler{
		appName:    appName,
		appVersion: appVersion,
		logger:     logger,
	}
}

// Check handles GET /health.
func (h *HealthHandler) Check(w http.ResponseWriter, r *http.Request) {
	writeJSON(w, http.StatusOK, HealthResponse{
		Status:      "healthy",
		Application: h.appName,
		Version:     h.appVersion,
	}, h.logger)
}

func writeJSON(w http.ResponseWriter, statusCode int, payload any, logger *slog.Logger) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(statusCode)
	if err := json.NewEncoder(w).Encode(payload); err != nil && logger != nil {
		logger.Error("failed to encode json response", slog.String("error", err.Error()))
	}
}

func writeError(w http.ResponseWriter, statusCode int, message string, logger *slog.Logger) {
	writeJSON(w, statusCode, ErrorResponse{Error: message}, logger)
}

