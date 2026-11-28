import torch
import torch.nn as nn
import torch.optim as optim
from sklearn.model_selection import train_test_split
import numpy as np

# ========== 1. 构造带噪声的非线性数据（抛物线） ==========
X = np.linspace(-5, 5, 1000).reshape(-1, 1)
y = 0.5 * X**2 + 2 * X + 1 + np.random.normal(0, 0.5, X.shape)  # 带噪声的抛物线

# 划分训练集、验证集、测试集
X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.3, random_state=42)
X_val, X_test, y_val, y_test = train_test_split(X_val, y_val, test_size=0.33, random_state=42)

# 转成PyTorch张量
X_train = torch.tensor(X_train, dtype=torch.float32)
y_train = torch.tensor(y_train, dtype=torch.float32)
X_val = torch.tensor(X_val, dtype=torch.float32)
y_val = torch.tensor(y_val, dtype=torch.float32)

# ========== 2. 定义极简2层深度学习模型 ==========
model = nn.Sequential(
    nn.Linear(1, 16),
    nn.ReLU(),
    nn.Linear(16, 1)
)

# 损失函数、优化器、学习率衰减
loss_fn = nn.MSELoss()
optimizer = optim.SGD(model.parameters(), lr=0.01)
scheduler = optim.lr_scheduler.StepLR(optimizer, step_size=100, gamma=0.9)  # 每100轮学习率×0.9

# ========== 3. 早停逻辑实现 ==========
best_val_loss = float('inf')
patience = 20  # 连续20轮验证集损失不下降就停止
patience_counter = 0
best_model_params = None

for epoch in range(10000):
    # 训练阶段
    model.train()
    y_pred_train = model(X_train)
    loss_train = loss_fn(y_pred_train, y_train)
    optimizer.zero_grad()
    loss_train.backward()
    optimizer.step()
    scheduler.step()  # 学习率衰减

    # 验证阶段
    model.eval()
    with torch.no_grad():  # 验证阶段不需要计算梯度
        y_pred_val = model(X_val)
        loss_val = loss_fn(y_pred_val, y_val)

    # 早停判断
    if loss_val < best_val_loss:
        best_val_loss = loss_val
        best_model_params = model.state_dict().copy()  # 保存验证集损失最低时的模型参数
        patience_counter = 0
    else:
        patience_counter += 1
        if patience_counter >= patience:
            print(f"早停！在第{epoch+1}轮停止训练，最佳验证集损失：{best_val_loss:.6f}")
            break

# 加载最佳模型参数
model.load_state_dict(best_model_params)