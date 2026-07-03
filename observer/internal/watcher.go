package internal

import (
	"context"
	"fmt"
	"time"
	corev1 "k8s.io/api/core/v1"
	metav1 "k8s.io/apimachinery/pkg/apis/meta/v1"
	"k8s.io/client-go/kubernetes"
)

type Watcher struct {
	predictor    *EWMAPredictor
	provider     MetricsProvider
	podName      string
	namespace    string
	threshold    float64
	interval     time.Duration
	clientset    *kubernetes.Clientset
}

// NewWatcher 创建观测器，需要传入 clientset 用于创建 Event
func NewWatcher(podName, namespace string, threshold float64, interval time.Duration, provider MetricsProvider, clientset *kubernetes.Clientset) *Watcher {
	return &Watcher{
		predictor: NewEWMAPredictor(0.3),
		provider:  provider,
		podName:   podName,
		namespace: namespace,
		threshold: threshold,
		interval:  interval,
		clientset: clientset,
	}
}

func (w *Watcher) Start() {
	fmt.Printf("[Watcher] 开始监控 Pod %s/%s, 阈值=%.0f%%, 采样间隔=%v\n",
		w.namespace, w.podName, w.threshold*100, w.interval)
	ticker := time.NewTicker(w.interval)
	defer ticker.Stop()

	for range ticker.C {
		cpuUsage := w.provider.GetPodCPUUsage(w.podName, w.namespace)
		smoothed := w.predictor.Update(cpuUsage)
		predicted := w.predictor.Predict()
		fmt.Printf("[Watcher] Pod=%s CPU=%.2f%% 平滑=%.2f%% 预测=%.2f%%\n",
			w.podName, cpuUsage*100, smoothed*100, predicted*100)

		if predicted > w.threshold {
			fmt.Printf("[ALERT] Pod %s 预测负载 %.2f%% 超过阈值 %.0f%%，建议扩容！\n",
				w.podName, predicted*100, w.threshold*100)
			if w.clientset != nil {
				w.createScaleEvent(predicted)
			} else {
				fmt.Println("[Watcher] clientset 为 nil，无法创建 Event")
			}
		}
	}
}

func (w *Watcher) createScaleEvent(predictedLoad float64) {
	event := &corev1.Event{
		ObjectMeta: metav1.ObjectMeta{
			GenerateName: "scale-suggestion-",
			Namespace:    w.namespace,
		},
		InvolvedObject: corev1.ObjectReference{
			Kind:       "Pod",
			Name:       w.podName,
			Namespace:  w.namespace,
		},
		Reason:  "ScaleRecommendation",
		Message: fmt.Sprintf("Predicted CPU load %.2f%% exceeds threshold %.0f%%, consider scaling up.", predictedLoad*100, w.threshold*100),
		Type:    "Normal",
		FirstTimestamp: metav1.Now(),
		LastTimestamp:  metav1.Now(),
		Count: 1,
	}
	_, err := w.clientset.CoreV1().Events(w.namespace).Create(context.TODO(), event, metav1.CreateOptions{})
	if err != nil {
		fmt.Printf("[Watcher] 创建 Event 失败: %v\n", err)
	} else {
		fmt.Printf("[Watcher] 已创建扩容建议 Event\n")
	}
}