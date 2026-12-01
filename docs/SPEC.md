# 创客设备培训推荐校准台 · 业务规格

创客中心设备管理员提交设备培训推荐展示。按设备能力和完课时点估计转化，将小样本分桶回退，并限制高需求设备的培训席位重复分配。

最终输出为受校准质量约束的培训位分配。决策状态以 `result.decision` 为准，`stages` 按计算顺序保留输入与结果摘要。

## 决策阶段

### `skill_exposures`

按展示标识去重，忽略截断后的展示并保留每条设备去向。

输入字段 `displays`（rows）、`audited_at`（int）。

可复算核对项 `counted_displays.0.device`、`after_audit`。

### `completion_labels`

只给已过完整表现窗的点击打标，右边界完课不会归入早先展示。

输入字段 `counted_displays`（rows）、`training`（rows）、`audited_at`（int）、`conversion_window`（int）。

可复算核对项 `training_labels`、`pending_training`。

### `equipment_estimator`

设备概率有 Beta 先验。校准使用逐曝光留一概率，避免拿同样本标签预测自身。

输入字段 `counted_displays`（rows）、`training_labels`（obj）。

可复算核对项 `device_predictions.Laser.cvr`、`holdout_predictions.0.pred`。

### `calibration_bins`

用左闭右开分桶，概率 1 归最后一箱。计算匹配概率与实际完课之间的 ECE。

输入字段 `holdout_predictions`（rows）、`bin_edges`（json）。

可复算核对项 `calibration.1.count`、`ece`。

### `seat_dispatch`

只有校准误差足够小和点击数达标的设备才分配正式席位，按设备去重。

输入字段 `device_predictions`（obj）、`calibration`（rows）、`pending_training`（words）、`ece`（json）、`capacity`（obj）、`min_clicks`（int）、`max_ece`（num）、`priority_devices`（words）。

可复算核对项 `decision`、`seat_register.0.device`、`seat_register.1.device`。

## 单据与核对

`rows` 是由对象组成的数组，`obj` 是键值对象，`words` 是字符串数组，`ints` 是整数数组。数值须有限。快照中的后续字段由前序模块派生。

单据时点使用业务输入约定的分钟或日序，具体单位见阶段规则。运行指纹以按键排序的 UTF-8 JSON 计算 SHA-256。相同单据与策略重跑生成同一指纹。

下游动作由 `result.handoff` 记录。业务状态与请求错误分别处理。字段缺失或无效返回 422。有效单据依据模块输出给出签发、冻结、转派或保留证据的结论。
