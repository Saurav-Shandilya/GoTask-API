package service

import (
	"context"
	"errors"
	"strings"

	"gotask-api/internal/models"
	"gotask-api/internal/repository"
)

const maxTitleLength = 255

// ErrInvalidInput indicates a client validation failure.
var ErrInvalidInput = errors.New("invalid input")

// ValidationError wraps ErrInvalidInput with a descriptive message.
type ValidationError struct {
	Message string
}

func (e *ValidationError) Error() string {
	return e.Message
}

func (e *ValidationError) Unwrap() error {
	return ErrInvalidInput
}

// TaskService provides business logic and validation for task operations.
type TaskService struct {
	repo repository.TaskRepository
}

// NewTaskService creates a new TaskService.
func NewTaskService(repo repository.TaskRepository) *TaskService {
	return &TaskService{repo: repo}
}

// CreateTask validates input and creates a new task.
func (s *TaskService) CreateTask(ctx context.Context, req models.CreateTaskRequest) (*models.Task, error) {
	title, err := validateTitle(req.Title)
	if err != nil {
		return nil, err
	}
	description := strings.TrimSpace(req.Description)

	return s.repo.Create(ctx, title, description)
}

// GetAllTasks returns all stored tasks.
func (s *TaskService) GetAllTasks(ctx context.Context) ([]models.Task, error) {
	return s.repo.GetAll(ctx)
}

// GetTaskByID retrieves a single task by its positive ID.
func (s *TaskService) GetTaskByID(ctx context.Context, id int64) (*models.Task, error) {
	if id <= 0 {
		return nil, &ValidationError{Message: "task id must be a positive integer"}
	}
	return s.repo.GetByID(ctx, id)
}

// UpdateTask validates and applies updates to an existing task.
func (s *TaskService) UpdateTask(ctx context.Context, id int64, req models.UpdateTaskRequest) (*models.Task, error) {
	if id <= 0 {
		return nil, &ValidationError{Message: "task id must be a positive integer"}
	}
	if req.Title == nil && req.Description == nil && req.Status == nil {
		return nil, &ValidationError{Message: "at least one field (title, description, or status) must be provided"}
	}

	existing, err := s.repo.GetByID(ctx, id)
	if err != nil {
		return nil, err
	}

	title := existing.Title
	if req.Title != nil {
		validatedTitle, err := validateTitle(*req.Title)
		if err != nil {
			return nil, err
		}
		title = validatedTitle
	}

	description := existing.Description
	if req.Description != nil {
		description = strings.TrimSpace(*req.Description)
	}

	status := existing.Status
	if req.Status != nil {
		if !req.Status.IsValid() {
			return nil, &ValidationError{Message: "status must be one of: pending, in_progress, completed"}
		}
		status = *req.Status
	}

	return s.repo.Update(ctx, id, title, description, status)
}

// DeleteTask deletes a task by its positive ID.
func (s *TaskService) DeleteTask(ctx context.Context, id int64) error {
	if id <= 0 {
		return &ValidationError{Message: "task id must be a positive integer"}
	}
	return s.repo.Delete(ctx, id)
}

func validateTitle(raw string) (string, error) {
	title := strings.TrimSpace(raw)
	if title == "" {
		return "", &ValidationError{Message: "title is required"}
	}
	if len(title) > maxTitleLength {
		return "", &ValidationError{Message: "title must not exceed 255 characters"}
	}
	return title, nil
}

