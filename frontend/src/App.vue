<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import {
  Activity,
  DoorOpen,
  History,
  LogOut,
  Settings,
  ShieldCheck,
  UserPlus,
  Users,
  X,
} from "lucide-vue-next";
import { api, type Employee, type Event, type User } from "./api/client";
import EventTable from "./components/EventTable.vue";
const user = ref<User | null>(null),
  loginError = ref(""),
  username = ref("admin"),
  password = ref("");
const tab = ref("live"),
  people = ref<Employee[]>([]),
  events = ref<Event[]>([]),
  health = ref<any>(null),
  config = ref<any>(null),
  error = ref("");
const unlockOpen = ref(false),
  reason = ref(""),
  unlockResult = ref(""),
  addOpen = ref(false);
const form = ref({
  employee_no: "",
  name: "",
  department: "",
  active: true,
  valid_until: null as string | null,
});
const nav = [
  ["live", "实时门禁", Activity],
  ["people", "人员管理", Users],
  ["events", "通行记录", History],
  ["settings", "系统设置", Settings],
] as const;
const title = computed(() => nav.find((x) => x[0] === tab.value)?.[1] || "");
async function load() {
  try {
    [people.value, events.value, health.value, config.value] =
      await Promise.all([
        api.people(),
        api.events(),
        api.health(),
        api.settings(),
      ]);
  } catch (e: any) {
    error.value = e.message;
  }
}
async function signIn() {
  try {
    user.value = await api.login(username.value, password.value);
    loginError.value = "";
    await load();
  } catch (e: any) {
    loginError.value = e.message;
  }
}
async function createPerson() {
  try {
    await api.createPerson(form.value);
    addOpen.value = false;
    form.value = {
      employee_no: "",
      name: "",
      department: "",
      active: true,
      valid_until: null,
    };
    people.value = await api.people();
  } catch (e: any) {
    error.value = e.message;
  }
}
async function unlock() {
  try {
    const r = await api.remoteUnlock(reason.value);
    unlockResult.value = r.confirmed
      ? "控制器已确认开门"
      : `开门失败：${r.status}`;
    reason.value = "";
    events.value = await api.events();
  } catch (e: any) {
    unlockResult.value = e.message;
  }
}
async function saveSecurity() {
  try {
    config.value = await api.updateSecurity({
      liveness_enabled: config.value.liveness_enabled,
      recognition_threshold: config.value.recognition_threshold,
    });
  } catch (e: any) {
    error.value = e.message;
  }
}
async function logout() {
  await api.logout();
  user.value = null;
}
onMounted(async () => {
  try {
    user.value = await api.me();
    await load();
  } catch {}
});
</script>
<template>
  <main v-if="!user" class="login-shell">
    <section class="login-panel">
      <div class="brand-mark"><ShieldCheck /></div>
      <h1>衡鉴门禁</h1>
      <p>本地人脸识别管理系统</p>
      <form @submit.prevent="signIn">
        <label
          >管理员账号<input v-model="username" autocomplete="username" /></label
        ><label
          >密码<input
            v-model="password"
            type="password"
            autocomplete="current-password"
        /></label>
        <p v-if="loginError" class="error">{{ loginError }}</p>
        <button class="primary">登录系统</button>
      </form>
    </section>
    <aside>
      <div>
        <span>LOCAL ACCESS / 01</span>
        <h2>数据留在现场，决策发生在门前。</h2>
        <p>识别、活体检测与通行审计均在公司内网完成。</p>
      </div>
    </aside>
  </main>
  <div v-else class="shell">
    <aside class="sidebar">
      <div class="brand">
        <ShieldCheck />
        <div><b>衡鉴门禁</b><small>LOCAL ACCESS</small></div>
      </div>
      <nav>
        <button
          v-for="[key, label, Icon] in nav"
          :class="{ active: tab === key }"
          @click="tab = key"
        >
          <component :is="Icon" />{{ label }}
        </button>
      </nav>
      <div class="account">
        <div>
          <b>{{ user.username }}</b
          ><small>{{
            user.role === "system_admin" ? "系统管理员" : "门禁管理员"
          }}</small>
        </div>
        <button title="退出" @click="logout"><LogOut /></button>
      </div>
    </aside>
    <section class="workspace">
      <header>
        <div>
          <small>MAIN DOOR / HQ</small>
          <h1>{{ title }}</h1>
        </div>
        <div class="status" :class="health?.status">
          <i></i
          >{{ health?.status === "ready" ? "系统就绪" : "部分组件未就绪" }}
        </div>
      </header>
      <p v-if="error" class="banner">
        {{ error }}<button @click="error = ''">×</button>
      </p>
      <template v-if="tab === 'live'"
        ><div class="live-grid">
          <section class="camera">
            <div class="camera-empty">
              <Activity /><b>等待摄像头接入</b
              ><span>配置 USB 或 RTSP 视频源后显示实时画面</span>
            </div>
            <div class="camera-meta">
              <span>MAIN DOOR</span
              ><span
                >活体检测 {{ config?.liveness_enabled ? "开启" : "关闭" }}</span
              >
            </div>
          </section>
          <aside class="device-panel">
            <h2>设备状态</h2>
            <dl>
              <div>
                <dt>数据库</dt>
                <dd class="ok">{{ health?.components.database }}</dd>
              </div>
              <div>
                <dt>摄像头</dt>
                <dd>{{ health?.components.camera }}</dd>
              </div>
              <div>
                <dt>识别引擎</dt>
                <dd>{{ health?.components.recognition }}</dd>
              </div>
              <div>
                <dt>门锁控制器</dt>
                <dd class="ok">{{ health?.components.door }}</dd>
              </div>
            </dl>
            <button class="unlock" @click="unlockOpen = true">
              <DoorOpen />远程开门
            </button>
          </aside>
        </div>
        <section class="section">
          <div class="section-head">
            <h2>最近通行</h2>
            <button @click="tab = 'events'">查看全部</button>
          </div>
          <EventTable :events="events.slice(0, 6)" /></section
      ></template>
      <template v-if="tab === 'people'"
        ><section class="section">
          <div class="section-head">
            <div>
              <h2>员工档案</h2>
              <p>{{ people.length }} 名员工</p>
            </div>
            <button class="primary compact" @click="addOpen = true">
              <UserPlus />新增员工
            </button>
          </div>
          <table>
            <thead>
              <tr>
                <th>工号</th>
                <th>姓名</th>
                <th>部门</th>
                <th>状态</th>
                <th>有效期</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="p in people">
                <td class="mono">{{ p.employee_no }}</td>
                <td>
                  <b>{{ p.name }}</b>
                </td>
                <td>{{ p.department || "—" }}</td>
                <td>
                  <span class="tag" :class="{ off: !p.active }">{{
                    p.active ? "启用" : "停用"
                  }}</span>
                </td>
                <td>
                  {{
                    p.valid_until
                      ? new Date(p.valid_until).toLocaleDateString()
                      : "长期"
                  }}
                </td>
              </tr>
              <tr v-if="!people.length">
                <td colspan="5" class="empty">暂无员工，先录入第一位员工</td>
              </tr>
            </tbody>
          </table>
        </section></template
      >
      <template v-if="tab === 'events'"
        ><section class="section">
          <div class="section-head">
            <div>
              <h2>通行与开门事件</h2>
              <p>识别结果与控制器确认分别记录</p>
            </div>
          </div>
          <EventTable :events="events" /></section
      ></template>
      <template v-if="tab === 'settings'"
        ><div class="settings-grid">
          <section class="section">
            <h2>识别安全</h2>
            <label class="switch-row"
              ><span><b>活体检测</b><small>生产环境建议始终开启</small></span
              ><input
                v-model="config.liveness_enabled"
                type="checkbox"
                :disabled="user.role !== 'system_admin'" /></label
            ><label class="field-row"
              ><span
                >识别阈值 <b>{{ config.recognition_threshold }}</b></span
              ><input
                v-model.number="config.recognition_threshold"
                type="range"
                min="0.3"
                max="0.9"
                step="0.01"
                :disabled="user.role !== 'system_admin'" /></label
            ><button
              class="primary compact"
              :disabled="user.role !== 'system_admin'"
              @click="saveSecurity"
            >
              保存安全设置
            </button>
          </section>
          <section class="section">
            <h2>数据保留</h2>
            <div class="metric">
              <b>{{ config.capture_retention_days }} 天</b
              ><span>通行抓拍自动清理周期</span>
            </div>
            <p class="note">
              员工删除时同时移除注册照和人脸特征，历史事件仅保留去标识化审计字段。
            </p>
          </section>
        </div></template
      >
    </section>
    <div v-if="unlockOpen" class="modal-bg">
      <form class="modal" @submit.prevent="unlock">
        <button type="button" class="close" @click="unlockOpen = false">
          <X /></button
        ><DoorOpen class="modal-icon" />
        <h2>远程开门</h2>
        <p>操作将写入审计日志。请确认现场人员身份和门锁状态。</p>
        <label
          >开门原因<textarea
            v-model="reason"
            minlength="5"
            maxlength="200"
            required
            placeholder="例如：前台已人工核验身份"
          ></textarea>
        </label>
        <p v-if="unlockResult" class="result">{{ unlockResult }}</p>
        <button class="danger" :disabled="reason.trim().length < 5">
          确认开门
        </button>
      </form>
    </div>
    <div v-if="addOpen" class="modal-bg">
      <form class="modal" @submit.prevent="createPerson">
        <button type="button" class="close" @click="addOpen = false">
          <X /></button
        ><UserPlus class="modal-icon" />
        <h2>新增员工</h2>
        <div class="form-grid">
          <label>工号<input v-model="form.employee_no" required /></label
          ><label>姓名<input v-model="form.name" required /></label
          ><label>部门<input v-model="form.department" /></label>
        </div>
        <button class="primary">创建员工</button>
      </form>
    </div>
  </div>
</template>
