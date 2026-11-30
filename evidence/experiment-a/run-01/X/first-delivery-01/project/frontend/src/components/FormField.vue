<script setup>
defineProps({ id: String, label: String, error: String, hint: String, modelValue: String, type: { type: String, default: 'text' }, autocomplete: String })
defineEmits(['update:modelValue'])
</script>

<template>
  <div class="form-field">
    <label :for="id">{{ label }}</label>
    <input :id="id" :value="modelValue" :type="type" :autocomplete="autocomplete"
      :aria-invalid="!!error" :aria-describedby="[hint && `${id}-hint`, error && `${id}-error`].filter(Boolean).join(' ') || undefined"
      @input="$emit('update:modelValue', $event.target.value)" />
    <p v-if="hint" :id="`${id}-hint`" class="muted field-hint">{{ hint }}</p>
    <p v-if="error" :id="`${id}-error`" class="field-error">{{ error }}</p>
  </div>
</template>
