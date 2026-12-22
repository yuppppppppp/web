<script setup lang="ts">
const user = useUser()
const liveConnection = useLiveConnection()

async function logout() {
  await $fetch('/bff/logout', { method: 'POST' }).catch(() => {})
  user.value = null
  await navigateTo('/')
}
</script>

<template>
  <header class="header">
    <div class="container header__inner">
      <NuxtLink to="/" class="header__logo">WEB-ОИС</NuxtLink>
      <span class="header__tagline">студенческая афиша</span>
      <span class="live-indicator" :class="`live-indicator--${liveConnection}`" role="status">
        <template v-if="liveConnection === 'connected'">&#9679; &#1085;&#1072; &#1089;&#1074;&#1103;&#1079;&#1080;</template>
        <template v-else-if="liveConnection === 'connecting'">&#9675; &#1087;&#1077;&#1088;&#1077;&#1087;&#1086;&#1076;&#1082;&#1083;&#1102;&#1095;&#1072;&#1077;&#1084;&#1089;&#1103;&#8230;</template>
        <template v-else>&#9675; &#1085;&#1077;&#1090; &#1089;&#1074;&#1103;&#1079;&#1080;</template>
      </span>
      <nav class="header__nav">
        <template v-if="user">
          <NuxtLink v-if="user.role !== 'student'" to="/events/new">Создать</NuxtLink>
          <NuxtLink to="/me">Мои записи</NuxtLink>
          <span class="header__user">{{ user.full_name }}</span>
          <button class="header__logout" @click="logout">Выйти</button>
        </template>
        <NuxtLink v-else to="/login">Войти</NuxtLink>
      </nav>
    </div>
  </header>
</template>
