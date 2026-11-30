<script setup>
defineProps({ error: Boolean })
</script>

<template>
  <div class="notice" :class="{ error }" :role="error ? 'alert' : 'status'">
    <slot />
  </div>
</template>
