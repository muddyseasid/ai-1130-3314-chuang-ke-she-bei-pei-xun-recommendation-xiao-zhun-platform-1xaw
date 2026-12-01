> 本地环境准备见 [RUNNING.md](RUNNING.md)。当前执行环境不提供 Docker，不要先尝试 `docker compose`。

# 创客设备培训推荐校准台

创客中心设备管理员用它处理设备培训推荐展示，取得受校准质量约束的培训位分配。按设备能力和完课时点估计转化，将小样本分桶回退，并限制高需求设备的培训席位重复分配。

## 启动与演示

```bash
docker compose up -d --build --wait
docker compose exec -T app python -m maker_prob.cli assign-training --summary
docker compose exec -T app python -m maker_prob.cli assign-training --case exception --summary
docker compose exec -T app python -m maker_prob.cli inspect skill_exposures
docker compose exec -T app pytest -q
```

- 接口文档 `http://127.0.0.1:18273/docs`
- 工作台 `http://127.0.0.1:18273/`

调用 `/api/scenarios/regular` 或 `/api/scenarios/exception` 取业务单据，将其中的 `values` 原样 POST 到 `/api/run`。单独执行阶段时，可在接口文档里查看阶段契约。

CLI 的 `--input` 支持 JSON 文件与标准输入 `-`。`--stop-at` 可以在任一阶段停算。可将完整输出保存到文件，再执行 `verify <决策单路径> --input <原单据路径>` 核对。

[业务规格](docs/SPEC.md)
