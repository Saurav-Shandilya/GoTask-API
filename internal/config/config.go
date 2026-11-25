package config

import (
	"fmt"
	"net"
	"net/url"
	"os"
	"strconv"
	"strings"
	"time"
)

// Config holds application and database configuration loaded from environment variables.
type Config struct {
	AppName    string
	AppPort    string
	AppEnv     string
	AppVersion string

	DBHost            string
	DBPort            string
	DBUser            string
	DBPassword        string
	DBName            string
	DBSSLMode         string
	DBMaxOpenConns    int
	DBMaxIdleConns    int
	DBConnMaxLifetime time.Duration
	DBConnMaxIdleTime time.Duration
}

// Load reads configuration from environment variables and validates required values.
func Load() (*Config, error) {
	cfg := &Config{
		AppName:    getEnvOrDefault("APP_NAME", "gotask-api"),
		AppPort:    getEnvOrDefault("APP_PORT", "8080"),
		AppEnv:     getEnvOrDefault("APP_ENV", "development"),
		AppVersion: getEnvOrDefault("APP_VERSION", "1.0.0"),

		DBHost:     getEnvOrDefault("DB_HOST", "localhost"),
		DBPort:     getEnvOrDefault("DB_PORT", "5432"),
		DBUser:     strings.TrimSpace(os.Getenv("DB_USER")),
		DBPassword: os.Getenv("DB_PASSWORD"),
		DBName:     strings.TrimSpace(os.Getenv("DB_NAME")),
		DBSSLMode:  getEnvOrDefault("DB_SSLMODE", "disable"),
	}

	if err := validatePort("APP_PORT", cfg.AppPort); err != nil {
		return nil, err
	}
	if err := validatePort("DB_PORT", cfg.DBPort); err != nil {
		return nil, err
	}

	if cfg.DBUser == "" {
		return nil, fmt.Errorf("missing required environment variable: DB_USER")
	}
	if cfg.DBPassword == "" {
		return nil, fmt.Errorf("missing required environment variable: DB_PASSWORD")
	}
	if cfg.DBName == "" {
		return nil, fmt.Errorf("missing required environment variable: DB_NAME")
	}

	var err error
	cfg.DBMaxOpenConns, err = getEnvIntOrDefault("DB_MAX_OPEN_CONNS", 25)
	if err != nil {
		return nil, err
	}
	cfg.DBMaxIdleConns, err = getEnvIntOrDefault("DB_MAX_IDLE_CONNS", 5)
	if err != nil {
		return nil, err
	}
	cfg.DBConnMaxLifetime, err = getEnvDurationOrDefault("DB_CONN_MAX_LIFETIME", 5*time.Minute)
	if err != nil {
		return nil, err
	}
	cfg.DBConnMaxIdleTime, err = getEnvDurationOrDefault("DB_CONN_MAX_IDLE_TIME", 2*time.Minute)
	if err != nil {
		return nil, err
	}

	return cfg, nil
}

// DSN returns a PostgreSQL connection URI built from the configuration.
// Do not log or return the output of DSN in error messages or responses.
func (c *Config) DSN() string {
	query := url.Values{}
	query.Set("sslmode", c.DBSSLMode)

	u := &url.URL{
		Scheme:   "postgres",
		User:     url.UserPassword(c.DBUser, c.DBPassword),
		Host:     net.JoinHostPort(c.DBHost, c.DBPort),
		Path:     "/" + c.DBName,
		RawQuery: query.Encode(),
	}
	return u.String()
}

func getEnvOrDefault(key, fallback string) string {
	val := strings.TrimSpace(os.Getenv(key))
	if val == "" {
		return fallback
	}
	return val
}

func getEnvIntOrDefault(key string, fallback int) (int, error) {
	raw := strings.TrimSpace(os.Getenv(key))
	if raw == "" {
		return fallback, nil
	}
	val, err := strconv.Atoi(raw)
	if err != nil || val <= 0 {
		return 0, fmt.Errorf("invalid integer value for %s", key)
	}
	return val, nil
}

func getEnvDurationOrDefault(key string, fallback time.Duration) (time.Duration, error) {
	raw := strings.TrimSpace(os.Getenv(key))
	if raw == "" {
		return fallback, nil
	}
	val, err := time.ParseDuration(raw)
	if err != nil || val <= 0 {
		return 0, fmt.Errorf("invalid duration value for %s", key)
	}
	return val, nil
}

func validatePort(key, portStr string) error {
	port, err := strconv.Atoi(portStr)
	if err != nil || port < 1 || port > 65535 {
		return fmt.Errorf("invalid port for %s: %q", key, portStr)
	}
	return nil
}

