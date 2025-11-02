<template>
  <div class="agenda-synch-modal">
    <div class="agenda-synch-modal-container">
      <div class="close" @click="closePopup">
        <i class="fa-solid fa-xmark fa-lg" />
      </div>
      <h1 class="header">
        {{ $t('components.agenda_synch_modal.label_header') }}
      </h1>
      <p class="description">
        {{ $t('components.agenda_synch_modal.label_description') }}
      </p>
      <span class="secondary-description">
        <router-link
          :to="useGetLocalizedPath(`${HelpdeskRoutes.Main}/landlords/how-does-calendar-synchronization-work`)"
          class="link"
          target="_blank"
        >
          {{ $t('components.agenda_synch_modal.link_text') }}
        </router-link>
      </span>
      <div class="buttons">
        <WMButton
          ghost
          small
          icon-class-name="fa-solid fa-calendar-days fa-sm"
          @click="goToAgenda"
        >
          <span style="margin-left: 5px">{{
            $t('components.agenda_synch_modal.action_button_text')
          }}</span>
        </WMButton>
        <WMButton
          color="accent"
          ghost
          small
          icon-class-name="fa-solid fa-arrow-left fa-sm"
          @click="closePopup"
        >
          <span style="margin-left: 5px">{{
            $t('components.delete_confirmation.button_label_back')
          }}</span>
        </WMButton>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, SetupContext } from '@vue/composition-api';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { HelpdeskRoutes } from '@/Helpdesk/helpdesk.const';

export default defineComponent({
  setup(_: any, context: SetupContext) {
    const { emit } = context;

    const closePopup = (): void => {
      emit('close');
    };

    const goToAgenda = (): void => {
      emit('close');
      emit('agenda');
    };

    return {
      HelpdeskRoutes,
      closePopup,
      goToAgenda,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.agenda-synch-modal {
  position: fixed;
  top: 0;
  left: 0;
  z-index: 9999;
  width: 100%;
  height: 100%;
  background-color: rgba(var.$dark-1, 0.8);
  @include mixins.flex-center;

  .agenda-synch-modal-container {
    padding: 24px;
    background-color: var.$white;
    border-radius: 4px;
    text-align: center;
    position: relative;

    .header {
      @include mixins.font-28px-38lh-Black;
    }

    .description {
      margin: 6px 0 15px 0;
      color: var.$dark-2;
      @include mixins.font-18px-24lh-Regular;
    }

    .close {
      padding: 0;
      border: 0;
      position: absolute;
      top: 10px;
      right: 10px;
      cursor: pointer;
      background-color: transparent;

      i {
        color: var.$dark-3;
      }
    }

    .buttons {
      margin-top: 25px;
      @include mixins.flex-center;

      .primary {
        margin-right: 10px;
      }
    }
  }
}
</style>
