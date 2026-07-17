<script setup lang="ts">
import type { Event } from "../api/client";
defineProps<{ events: Event[] }>();
const labels: Record<string, string> = { granted: "已开门", denied: "已拒绝", unknown: "陌生人", liveness_failed: "活体失败", unlock_failed: "开门失败" };
</script>
<template>
  <table><thead><tr><th>时间</th><th>人员/来源</th><th>结果</th><th>说明</th></tr></thead>
    <tbody><tr v-for="event in events" :key="event.id"><td class="mono">{{ new Date(event.created_at).toLocaleString() }}</td><td><b>{{ event.employee_label || event.source }}</b></td><td><span class="tag" :class="event.result">{{ labels[event.result] || event.result }}</span></td><td>{{ event.reason || "-" }}</td></tr><tr v-if="!events.length"><td colspan="4" class="empty">暂无通行记录</td></tr></tbody>
  </table>
</template>
