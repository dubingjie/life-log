<script setup>
defineProps({
  size: { type: Number, default: 40 },
})
</script>

<template>
  <div class="seal" :style="{ width: size + 'px', height: size + 'px' }">
    <span :style="{ fontSize: size * 0.4 + 'px' }">廿一</span>
  </div>
</template>

<style scoped>
/* 金色圆角方印，与原型图顶栏 Logo 一致 */
.seal {
  display: flex;
  align-items: center;
  justify-content: center;
  background: #b8913c;
  color: #fffdf8;
  border-radius: 5px;
  box-shadow: 0 1px 3px rgba(58, 50, 41, 0.2);
  flex-shrink: 0;
  user-select: none;
  transition: transform 0.2s ease;
}
.seal:hover {
  transform: rotate(3deg);
}
.seal span {
  font-family: var(--font-serif);
  letter-spacing: 0;
  line-height: 1;
}
</style>
