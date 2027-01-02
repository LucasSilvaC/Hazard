FROM golang:1.26-alpine AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY *.go ./
RUN CGO_ENABLED=0 go build -trimpath -o /hazard-api .

FROM alpine:3.23
COPY --from=build /hazard-api /usr/local/bin/hazard-api
USER 65534:65534
ENTRYPOINT ["hazard-api"]
