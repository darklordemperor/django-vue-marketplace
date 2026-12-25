<script setup lang="ts">
import { RouterView } from 'vue-router'
import AppStartSkeleton from '@/core/layouts/AppStartSkeleton.vue'
</script>

<template>
  <RouterView v-slot="{ Component }">
    <component :is="Component" v-if="Component" />
    <AppStartSkeleton v-else />
  </RouterView>
</template>
