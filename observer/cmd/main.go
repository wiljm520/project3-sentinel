package main

import (
	"fmt"
	"os"
	"sentinel-observer/internal"
	"time"
	"k8s.io/client-go/kubernetes"
	"k8s.io/client-go/rest"
	"k8s.io/client-go/tools/clientcmd"
)

// getRestConfig 获取 Kubernetes 配置：容器内用 InClusterConfig，本地用 kubeconfig
func getRestConfig() (*rest.Config, error) {
	// 尝试 InClusterConfig（容器内运行）
	config, err := rest.InClusterConfig()
	if err == nil {
		fmt.Println("[Config] 使用 InClusterConfig 成功")
		return config, nil
	}
	fmt.Printf("[Config] InClusterConfig 不可用 (%v)\n", err)

	// 尝试 KUBECONFIG 环境变量
	kubeconfigEnv := os.Getenv("KUBECONFIG")
	if kubeconfigEnv != "" {
		fmt.Printf("[Config] 尝试 KUBECONFIG 环境变量: %s\n", kubeconfigEnv)
		config, err = clientcmd.BuildConfigFromFlags("", kubeconfigEnv)
		if err == nil {
			fmt.Println("[Config] 使用 KUBECONFIG 环境变量成功")
			return config, nil
		}
		fmt.Printf("[Config] KUBECONFIG 环境变量加载失败: %v\n", err)
	}

	// 尝试默认路径 ~/.kube/config
	homeDir, _ := os.UserHomeDir()
	defaultPath := homeDir + "/.kube/config"
	if _, err := os.Stat(defaultPath); err == nil {
		fmt.Printf("[Config] 尝试默认路径: %s\n", defaultPath)
		config, err = clientcmd.BuildConfigFromFlags("", defaultPath)
		if err == nil {
			fmt.Println("[Config] 使用默认路径成功")
			return config, nil
		}
	}

	// 最后尝试 clientcmd 默认搜索
	fmt.Println("[Config] 尝试 clientcmd 默认搜索...")
	config, err = clientcmd.BuildConfigFromFlags("", "")
	if err != nil {
		return nil, fmt.Errorf("无法加载任何 Kubernetes 配置: %v", err)
	}
	return config, nil
}

func main() {
	config, err := getRestConfig()
	if err != nil {
		fmt.Printf("[Main] 无法获取 Kubernetes 配置: %v\n", err)
		return
	}

	provider, err := internal.NewRealMetricsProviderWithConfig(config)
	if err != nil {
		fmt.Printf("[Main] 无法创建指标提供者: %v\n", err)
		return
	}

	clientset, err := kubernetes.NewForConfig(config)
	if err != nil {
		fmt.Printf("[Main] 无法创建 clientset: %v\n", err)
		return
	}

	watcher := internal.NewWatcher("my-app", "default", 0.8, 10*time.Second, provider, clientset)
	fmt.Println("[Main] 开始监控 my-app Pod（持续运行）")
	watcher.Start()
}