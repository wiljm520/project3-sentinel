# 构建阶段
FROM golang:1.26-alpine AS builder
WORKDIR /app
# 设置国内 Go 代理（goproxy.cn 国内可直接访问）
ENV GOPROXY=https://goproxy.cn,direct
ENV GOSUMDB=off
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 GOOS=linux go build -o observer ./cmd

# 运行阶段
FROM alpine:latest
RUN apk add --no-cache ca-certificates
COPY --from=builder /app/observer /observer
ENTRYPOINT ["/observer"]