<template>
  <ModalPopup
    v-if="value"
    v-scroll-lock="value"
    class="confirmation-popup"
    @close="$emit('input', false)"
  >
    <div class="booking-confirmation">
      <h1 class="header">
        {{ $t('booking.availability.save.confirmation.heading') }}
      </h1>
      <p v-if="isProspectSpace" class="description">
        {{ $t('booking.confirmation_modal.prospect_space_confirmation_text') }}
      </p>
      <p v-else class="description">
        {{ $t('booking.confirmation_modal.main_text') }}
      </p>
      <div class="buttons">
        <WMButton
          color="primary"
          small
          icon-class-name="fa-solid fa-check fa-xs"
          @click="
            $emit('action');
            $emit('close');
          "
        >
          <span style="margin-left: 5px">{{
            $t('booking.confirmation_modal.proceed_button_text')
          }}</span>
        </WMButton>
        <WMButton
          color="accent"
          :small="true"
          icon-class-name="fa-solid fa-arrow-left fa-xs"
          @click="$emit('close')"
        >
          <span style="margin-left: 5px">{{
            $t('booking.confirmation_modal.back_button_text')
          }}</span>
        </WMButton>
      </div>
    </div>
  </ModalPopup>
</template>

<script lang="ts">
import ModalPopup from '@/shared/components/ModalPopup.vue';
import { defineComponent } from '@vue/composition-api';

export default defineComponent({
  components: {
    ModalPopup
  },
  props: {
    value: {
      type: Boolean,
      default: false
    },
    isProspectSpace: {
      type: Boolean,
      default: false
    }
  },
  setup(_, { emit }) {
    const onClose = (): void => {
      emit('close');
    };
    return {
      onClose
    };
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.confirmation-popup ::v-deep {
  .modal {
    padding: 40px !important;
  }

  @media #{var.$small} {
    .modal {
      padding: 25px !important;

      .close ::v-deep {
        right: 15px !important;
      }
    }
  }
}

.booking-confirmation {
  display: flex;
  flex-direction: column;

  .header {
    text-align: center;
  }

  .description {
    max-width: 500px;
    text-align: center;
  }

  .buttons {
    margin-top: 20px;
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;

    .primary {
      margin-right: 10px;
    }
  }

  @media #{var.$small} {
    .header {
      text-align: center;
    }

    .buttons {
      margin-top: 20px;
      display: flex;
      flex-wrap: wrap;
      justify-content: center;

      button {
        width: 100%;
        margin-bottom: 15px;
        height: unset;

        &:last-child {
          margin-bottom: 0;
        }
      }

      .primary {
        margin-right: 0;
      }
    }
  }
}
</style>
