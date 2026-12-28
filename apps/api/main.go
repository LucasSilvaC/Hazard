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

func main() {
	address, err := configuredAddress(os.Getenv("HAZARD_API_ADDR"))
	if err != nil {
		log.Fatal(err)
	}
	databaseURL := os.Getenv("HAZARD_DATABASE_URL")
	if databaseURL == "" {
		log.Fatal("HAZARD_DATABASE_URL is required")
	}
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt, syscall.SIGTERM)
	defer stop()
	startupContext, cancelStartup := context.WithTimeout(ctx, 10*time.Second)
	database, err := newPostgresStore(startupContext, databaseURL)
	cancelStartup()
	if err != nil {
		log.Fatal("database startup failed")
	}
	defer database.Close()
	server := &http.Server{
		Addr:              address,
		Handler:           (api{store: database}).routes(),
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       15 * time.Second,
		WriteTimeout:      30 * time.Second,
		IdleTimeout:       60 * time.Second,
	}
	errorsOut := make(chan error, 1)
	go func() {
		errorsOut <- server.ListenAndServe()
	}()
	select {
	case <-ctx.Done():
		shutdownContext, cancel := context.WithTimeout(context.Background(), 10*time.Second)
		defer cancel()
		if err := server.Shutdown(shutdownContext); err != nil {
			log.Fatal("server shutdown failed")
		}
	case err := <-errorsOut:
		if !errors.Is(err, http.ErrServerClosed) {
			log.Fatal(fmt.Errorf("server stopped: %w", err))
		}
	}
}

func configuredAddress(address string) (string, error) {
	if address == "" {
		address = "127.0.0.1:8080"
	}
	parsed, err := parseListenAddress(address)
	if err != nil {
		return "", err
	}
	_, port, _ := net.SplitHostPort(parsed)
	portNumber, err := strconv.Atoi(port)
	if err != nil || portNumber < 1 || portNumber > 65535 {
		return "", fmt.Errorf("listen port must be between 1 and 65535")
	}
	return parsed, nil
}
