import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from torchvision import datasets, transforms, models
import time

# ======================
# 🔥 强制使用 GPU
# ======================
device = torch.device("cuda")
print(f"✅ 使用设备: {device}")
print(f"✅ GPU 型号: {torch.cuda.get_device_name(0)}")
print(f"✅ 可用显存: {torch.cuda.get_device_properties(0).total_memory / 1024**3:.1f} GB")

# ======================
# 超重量级配置
# ======================
batch_size = 256        # 大批次 -> 吃满显存
lr = 0.001
epochs = 10             # 多次迭代 -> 长时间压力测试

# ======================
# 数据增强 + 加载
# ======================
transform = transforms.Compose([
    transforms.Resize((32, 32)),
    transforms.RandomHorizontalFlip(),
    transforms.ToTensor(),
])

train_dataset = datasets.CIFAR10(root='./data', train=True, download=True, transform=transform)
train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True, num_workers=2)

# ======================
# 大型模型：ResNet50（非常吃算力）
# ======================
model = models.resnet50(pretrained=False).to(device)

# ======================
# 优化器 + 损失
# ======================
criterion = nn.CrossEntropyLoss()
optimizer = optim.SGD(model.parameters(), lr=lr, momentum=0.9, weight_decay=5e-4)

# ======================
# 🔥 开始满负载训练
# ======================
print("\n🚀 开始 GPU 高性能测试...")
torch.cuda.empty_cache()  # 清空缓存
start_time = time.time()

for epoch in range(epochs):
    model.train()
    total_loss = 0
    correct = 0
    total = 0

    for batch_idx, (data, target) in enumerate(train_loader):
        data, target = data.to(device), target.to(device)

        optimizer.zero_grad()
        output = model(data)
        loss = criterion(output, target)
        loss.backward()
        optimizer.step()

        total_loss += loss.item()
        _, pred = output.max(1)
        correct += pred.eq(target).sum().item()
        total += target.size(0)

        if batch_idx % 50 == 0:
            print(f"Epoch {epoch+1} | Batch {batch_idx} | Loss {loss.item():.4f} | Acc {100.*correct/total:.2f}%")

    print(f"\n✅ Epoch {epoch+1} 结束 | 平均 Loss: {total_loss:.4f} | 准确率: {100.*correct/total:.2f}%\n")

end_time = time.time()
print(f"\n🎉 GPU 测试完成！总耗时: {end_time - start_time:.2f} 秒")