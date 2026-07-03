package internal

// EWMAPredictor 指数加权移动平均预测器
type EWMAPredictor struct {
	alpha       float64 // 平滑因子 (0 < alpha <= 1)
	value       float64 // 当前平滑值
	initialized bool
}

// NewEWMAPredictor 创建预测器，alpha 越大对新数据越敏感
func NewEWMAPredictor(alpha float64) *EWMAPredictor {
	if alpha <= 0 || alpha > 1 {
		alpha = 0.3 // 默认值
	}
	return &EWMAPredictor{alpha: alpha}
}

// Update 输入新观测值，返回平滑后的值
func (e *EWMAPredictor) Update(newVal float64) float64 {
	if !e.initialized {
		e.value = newVal
		e.initialized = true
	} else {
		e.value = e.alpha*newVal + (1-e.alpha)*e.value
	}
	return e.value
}

// Predict 返回下一时刻的预测值（当前平滑值）
func (e *EWMAPredictor) Predict() float64 {
	return e.value
}