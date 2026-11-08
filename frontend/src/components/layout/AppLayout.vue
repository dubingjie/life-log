<script setup>
import BottomBar from './BottomBar.vue'
import FabMenu from './FabMenu.vue'
import IndexRail from './IndexRail.vue'
import TopBar from './TopBar.vue'
</script>

<template>
  <div class="app-shell paper-grain">
    <TopBar />
    <IndexRail />
    <main class="main-area">
      <router-view v-slot="{ Component }">
        <transition name="fade-slide" mode="out-in">
          <component :is="Component" />
        </transition>
      </router-view>
    </main>
    <BottomBar />
    <FabMenu />
  </div>
</template>

<style scoped>
.app-shell {
  min-height: 100vh;
  /* 背景透明，让 body 的纸纹理透出来 */
}

.main-area {
  max-width: 1440px;
  margin: 0 auto;
  padding: 88px 280px 64px 40px;
  min-height: 100vh;
}

@media (max-width: 1280px) {
  .main-area {
    padding-right: 64px;
  }
}
@media (max-width: 1024px) {
  .main-area {
    padding: 88px 20px 64px;
  }
}
</style>
