<template>
  <div id="quality-helper">
    <WMModal v-model="enabled">
      <div class="helper">
        <WMButton @click="onLoadPhrase">
          {{ phraseButtonState }} Phrase Translation Tool
        </WMButton>
      </div>
    </WMModal>
  </div>
</template>

<script lang="ts">
import Vue from 'vue';
import { defineComponent, ref, onMounted } from '@vue/composition-api';
import { addPhraseApp, deletePhraseApp } from '@/quality/load-phraseapp';

export default defineComponent({
  setup() {
    const enabled = ref<boolean>(true);
    const phraseButtonState = ref<string>('');

    const onLoadPhrase = (): void => {
      const phraseAppEnabled: boolean =
        localStorage.getItem('phrase_enabled') === 'true';
      const vm: Undefined<Vue> = document.querySelector('#app')?.__vue__;

      if (!phraseAppEnabled) {
        localStorage.setItem('phrase_enabled', 'true');
        addPhraseApp();

        vm.$i18n.locale = false;
      } else {
        localStorage.setItem('phrase_enabled', 'false');
        vm.$i18n.locale = 'nl';
        deletePhraseApp();
        vm.$router.go('/');
      }

      enabled.value = false;
    };

    onMounted(() => {
      if (localStorage.phrase_enabled) {
        phraseButtonState.value =
          localStorage.getItem('phrase_enabled') === 'true' ? 'Remove' : 'Load';
      }
    });

    return {
      enabled,
      phraseButtonState,
      onLoadPhrase
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.modal__wrapper ::v-deep {
  z-index: 9996;
  .modal__popup {
    .helper {
      width: 100%;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;

      button {
        margin-bottom: 12px;
      }

      .primary-button {
        margin-top: 12px;
      }

      .error-message {
        color: var.$red-1;
        margin-top: 8px;
        @include mixins.font-16px-22lh-Regular;
      }
    }
  }
}
</style>
