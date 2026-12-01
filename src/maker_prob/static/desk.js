async function fetchRecord(path, body) {
  const request = body === undefined ? {} : {
    method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(body)
  };
  const response = await fetch(path, request);
  const document = await response.json();
  if (!response.ok) throw new Error(`服务返回 ${response.status}`);
  return document;
}

function cell(tag, content, style) {
  const element = document.createElement(tag);
  if (style) element.className = style;
  element.textContent = content;
  return element;
}

function caption(parent, title, detail) {
  const row = cell('div', '', 'metric');
  row.append(cell('dt', title), cell('dd', detail));
  parent.append(row);
}

function replace(target, parts) {
  document.querySelector(target).replaceChildren(...parts);
}

const localized = {
  SWITCH_INDEX_ALIAS:'批准切换', HOLD_INDEX_ALIAS:'暂停切换',
  ALLOCATE_TEST_FIRINGS:'下达试烧单', DEFER_NO_COMPATIBLE_KILN:'留待排窑',
  SIGN_PLANT_CATALOG:'同意上线', RETURN_CATALOG_FOR_REVIEW:'退回复核',
  ISSUE_TRAINING_SEATS:'发放培训席位', HOLD_TRAINING_SEATS:'暂缓培训席位',
  ISSUE_TIME_GRID:'已证实规则', PENDING_STREET_AUTHORITY:'待路政核实', ASK_LOCATION_OR_TIME:'待补位置或时段',
  PROTECTED_LOT_LOST:'受保护拍品缺失', ROLLBACK_NOT_READY:'回退代际未设置',
  RESTRICTED_ITEM_EXPOSED:'首屏出现禁售苗', REGION_GAIN_MISSED:'地区指标未达标',
  CALIBRATION_UNRELIABLE:'校准误差超标', NO_SUPPORTED_DEVICE:'样本支持不足'
};

async function renderScenario(form, evaluate) {
  const mark = document.querySelector('#state');
  const submit = form.querySelector('button[type="submit"]');
  submit.disabled = true;
  form.setAttribute('aria-busy','true');
  try {
    const name = new FormData(form).get('scenario');
    const source = await fetchRecord(`/api/scenarios/${name}`);
    const result = await fetchRecord('/api/run', source.values);
    evaluate(result);
    mark.textContent = localized[result.result.decision] ?? result.result.decision;
    mark.dataset.decision = result.result.decision;
  } catch (error) {
    mark.textContent = `暂时无法运行。${error.message}`;
    delete mark.dataset.decision;
  } finally {
    submit.disabled = false;
    form.removeAttribute('aria-busy');
  }
}

function bind(evaluate) {
  const form = document.querySelector('form');
  form.addEventListener('submit', event => {
    event.preventDefault();
    renderScenario(form, evaluate);
  });
  renderScenario(form, evaluate);
}

const namespace = 'http://www.w3.org/2000/svg';

function meter(bucket) {
  const figure = cell('figure','');
  const name = `${Math.round(bucket.lo*100)}–${Math.round(bucket.hi*100)}%`;
  const graphic = document.createElementNS(namespace, 'svg');
  graphic.setAttribute('viewBox','0 0 100 16');
  graphic.setAttribute('preserveAspectRatio','none');
  graphic.setAttribute('role','img');
  graphic.setAttribute('aria-label', bucket.count ? `预测 ${bucket.expected} 实际 ${bucket.observed}` : '本桶无样本');
  for (const [kind, proportion, y] of [['predicted',bucket.expected,1],['observed',bucket.observed,9]]) {
    const bar = document.createElementNS(namespace,'rect');
    bar.setAttribute('class',kind);
    bar.setAttribute('width',String((proportion ?? 0)*100));
    bar.setAttribute('height','6');
    bar.setAttribute('y',String(y));
    graphic.append(bar);
  }
  figure.append(cell('figcaption',name),graphic);
  return figure;
}

bind(receipt => {
  const result = receipt.result;
  const stats = document.querySelector('#metrics');
  stats.replaceChildren();
  caption(stats,'加权校准误差',result.ece === null ? '待定' : `${(result.ece*100).toFixed(1)}%`);
  caption(stats,'待结算',result.awaiting);
  caption(stats,'可培训设备',result.seat_register.length);
  caption(stats,'可发放',result.seat_register.reduce((total,row)=>total+row.seats,0));
  replace('#buckets',result.calibration_report.map(meter));
  replace('#bucket-counts',result.calibration_report.map(bucket=>cell('li',`${bucket.lo}–${bucket.hi} · ${bucket.count} 条`)));
  replace('#seats',result.seat_register.length ? result.seat_register.map(row=>cell('li',`${row.device} · ${row.seats} 席`)) : [cell('li','暂缓全部席位')]);
  replace('#problems',result.reasons.length ? result.reasons.map(code=>cell('li',localized[code] ?? code)) : [cell('li','无')]);
  document.querySelector('#receipt').textContent=`审核回执 ${receipt.receipt_sha256.slice(0,16)}`;
});
