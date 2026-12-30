package main

import (
	"context"
	"errors"
	"fmt"
	"log"
	"net"
	"net/http"
	"os"
	"os/signal"
	"strconv"
	"syscall"
	"time"
)

const (
	defaultListenAddress = "127.0.0.1:8080"
	startupTimeout       = 10 * time.Second
	shutdownTimeout      = 10 * time.Second
)

type serverConfig struct {
	listenAddress string
	databaseURL   string
}

func main() {
	cfg, err := loadConfig()
	if err != nil {
		log.Fatal(err)
	}
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	if err := run(ctx, cfg); err != nil {
		log.Fatal(err)
	}
}

func loadConfig() (serverConfig, error) {
	address, err := configuredAddress(os.Getenv("HAZARD_API_ADDR"))
	if err != nil {
		return serverConfig{}, err
	}
	databaseURL := os.Getenv("HAZARD_DATABASE_URL")
	if databaseURL == "" {
		return serverConfig{}, errors.New("HAZARD_DATABASE_URL is required")
	}
	return serverConfig{
		listenAddress: address,
		databaseURL:   databaseURL,
	}, nil
}

func run(ctx context.Context, cfg serverConfig) error {
	startupContext, cancelStartup := context.WithTimeout(ctx, startupTimeout)
	database, err := newPostgresStore(startupContext, cfg.databaseURL)
	cancelStartup()
	if err != nil {
		return errors.New("database startup failed")
	}
	defer database.Close()

	server := newHTTPServer(cfg.listenAddress, (api{store: database}).routes())
	return serveUntilShutdown(ctx, server)
}

func newHTTPServer(address string, handler http.Handler) *http.Server {
	return &http.Server{
		Addr:              address,
		Handler:           handler,
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       15 * time.Second,
		WriteTimeout:      30 * time.Second,
		IdleTimeout:       60 * time.Second,
	}
}

func serveUntilShutdown(ctx context.Context, server *http.Server) error {
	serverErrors := make(chan error, 1)
	go func() {
		serverErrors <- server.ListenAndServe()
	}()
	select {
	case <-ctx.Done():
		shutdownContext, cancel := context.WithTimeout(context.Background(), shutdownTimeout)
		defer cancel()
		if err := server.Shutdown(shutdownContext); err != nil {
			return fmt.Errorf("server shutdown failed: %w", err)
		}
		return nil
	case err := <-serverErrors:
		if errors.Is(err, http.ErrServerClosed) {
			return nil
		}
		return fmt.Errorf("server stopped: %w", err)
	}
}

func configuredAddress(address string) (string, error) {
	if address == "" {
		address = defaultListenAddress
	}
	return parseListenAddress(address)
}

func parseListenAddress(address string) (string, error) {
	host, port, err := net.SplitHostPort(address)
	if err != nil || port == "" {
		return "", errors.New("listen address must include an IP and port")
	}
	ip := net.ParseIP(host)
	if ip == nil || !ip.IsLoopback() {
		return "", errors.New("listen address must use a loopback IP")
	}
	portNumber, err := strconv.Atoi(port)
	if err != nil || portNumber < 1 || portNumber > 65535 {
		return "", errors.New("listen port must be between 1 and 65535")
	}
	return net.JoinHostPort(host, port), nil
}
