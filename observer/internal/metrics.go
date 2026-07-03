package internal

import (
	"context"
	"fmt"
	"math/rand"
	"time"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/client-go/kubernetes"
	"k8s.io/client-go/rest"
	"k8s.io/client-go/tools/clientcmd"
	metricsv1beta1 "k8s.io/metrics/pkg/client/clientset/versioned"
)

type MetricsProvider interface {
	GetPodCPUUsage(podName, namespace string) float64
	GetPodMemoryUsage(podName, namespace string) float64
}

type RealMetricsProvider struct {
	clientset     *kubernetes.Clientset
	metricsClient *metricsv1beta1.Clientset
}

// NewRealMetricsProvider 自动获取配置（本地开发用）
func NewRealMetricsProvider() (*RealMetricsProvider, error) {
	config, err := rest.InClusterConfig()
	if err != nil {
		config, err = clientcmd.BuildConfigFromFlags("", clientcmd.RecommendedHomeFile)
		if err != nil {
			return nil, fmt.Errorf("无法加载 kubeconfig: %v", err)
		}
	}
	return NewRealMetricsProviderWithConfig(config)
}

// NewRealMetricsProviderWithConfig 使用外部传入的 config
func NewRealMetricsProviderWithConfig(config *rest.Config) (*RealMetricsProvider, error) {
	clientset, err := kubernetes.NewForConfig(config)
	if err != nil {
		return nil, err
	}
	metricsClient, err := metricsv1beta1.NewForConfig(config)
	if err != nil {
		return nil, err
	}
	return &RealMetricsProvider{
		clientset:     clientset,
		metricsClient: metricsClient,
	}, nil
}

// GetPodCPUUsage 获取 Pod CPU 使用率（相对于 request）
func (r *RealMetricsProvider) GetPodCPUUsage(podName, namespace string) float64 {
	pm, err := r.metricsClient.MetricsV1beta1().PodMetricses(namespace).Get(context.TODO(), podName, metav1.GetOptions{})
	if err != nil {
		fmt.Printf("[Metrics] 获取 Pod %s 指标失败: %v\n", podName, err)
		return 0.0
	}
	if len(pm.Containers) == 0 {
		return 0.0
	}
	var totalUsage int64
	for _, c := range pm.Containers {
		totalUsage += c.Usage.Cpu().MilliValue()
	}
	pod, err := r.clientset.CoreV1().Pods(namespace).Get(context.TODO(), podName, metav1.GetOptions{})
	if err != nil {
		return 0.0
	}
	var totalRequest int64
	for _, c := range pod.Spec.Containers {
		if req, ok := c.Resources.Requests["cpu"]; ok {
			totalRequest += req.MilliValue()
		}
	}
	if totalRequest == 0 {
		nodeName := pod.Spec.NodeName
		node, err := r.clientset.CoreV1().Nodes().Get(context.TODO(), nodeName, metav1.GetOptions{})
		if err != nil {
			return 0.0
		}
		capacity := node.Status.Capacity["cpu"]
		totalRequest = capacity.MilliValue() / 2
	}
	ratio := float64(totalUsage) / float64(totalRequest)
	if ratio > 1.0 {
		ratio = 1.0
	}
	return ratio
}

// GetPodMemoryUsage 获取 Pod 内存使用率（相对于 request）
func (r *RealMetricsProvider) GetPodMemoryUsage(podName, namespace string) float64 {
	pm, err := r.metricsClient.MetricsV1beta1().PodMetricses(namespace).Get(context.TODO(), podName, metav1.GetOptions{})
	if err != nil {
		return 0.0
	}
	if len(pm.Containers) == 0 {
		return 0.0
	}
	var totalUsage int64
	for _, c := range pm.Containers {
		totalUsage += c.Usage.Memory().Value()
	}
	pod, err := r.clientset.CoreV1().Pods(namespace).Get(context.TODO(), podName, metav1.GetOptions{})
	if err != nil {
		return 0.0
	}
	var totalRequest int64
	for _, c := range pod.Spec.Containers {
		if req, ok := c.Resources.Requests["memory"]; ok {
			totalRequest += req.Value()
		}
	}
	if totalRequest == 0 {
		return 0.0
	}
	ratio := float64(totalUsage) / float64(totalRequest)
	if ratio > 1.0 {
		ratio = 1.0
	}
	return ratio
}

// ==================== 模拟实现 ====================
type MockMetricsProvider struct {
	baseCPU float64
	trend   float64
	rng     *rand.Rand
}

func NewMockMetricsProvider(baseCPU float64) *MockMetricsProvider {
	return &MockMetricsProvider{
		baseCPU: baseCPU,
		trend:   0.02,
		rng:     rand.New(rand.NewSource(time.Now().UnixNano())),
	}
}

func (m *MockMetricsProvider) GetPodCPUUsage(podName, namespace string) float64 {
	noise := m.rng.Float64()*0.1 - 0.05
	m.baseCPU += m.trend
	if m.baseCPU > 0.95 || m.baseCPU < 0.3 {
		m.trend = -m.trend
	}
	usage := m.baseCPU + noise
	if usage < 0.0 {
		usage = 0.0
	}
	if usage > 1.0 {
		usage = 1.0
	}
	return usage
}

func (m *MockMetricsProvider) GetPodMemoryUsage(podName, namespace string) float64 {
	return 0.5 + m.rng.Float64()*0.3
}