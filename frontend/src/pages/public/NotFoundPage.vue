<template>
  <q-page class="flex flex-center q-pa-lg">
    <div class="text-center">
      <div class="text-h2 text-primary q-mb-lg">404</div>
      <h1 class="page-title">{{ $t('not_found.title') }}</h1>
      <p class="muted">{{ $t('not_found.text') }}</p>
      <q-btn color="primary" unelevated no-caps to="/" :label="$t('not_found.home')" />
    </div>
  </q-page>
</template>
