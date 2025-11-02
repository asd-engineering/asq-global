<template>
  <ModalPopup
    v-if="value"
    v-scroll-lock="value"
    class="confirmation-popup"
    @close="$emit('input', false)"
  >
    <div class="delete-confirmation">
      <h1 class="header">
        {{ $t('profile.account_page.account_deletion_modal.heading') }}
      </h1>
      <p class="description">
        {{ $t('profile.account_page.account_deletion_modal.description') }}
      </p>
      <div class="buttons">
        <WMButton
          color="danger"
          icon-class-name="fa-solid fa-trash fa-sm"
          @click="
            $emit('action');
            $emit('close');
          "
        >
          <span style="margin-left: 5px">
            {{
              $t(
                'profile.account_page.account_deletion_modal.confirmation_button'
              )
            }}
          </span>
        </WMButton>
        <WMButton
          color="accent"
          icon-class-name="fa-solid fa-arrow-left fa-sm"
          @click="$emit('close')"
        >
          <span style="margin-left: 5px">
            {{
              $t('profile.account_page.account_deletion_modal.back_button_text')
            }}
          </span>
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
    padding: 40px 60px !important;
    max-width: 700px;
    h1 {
      text-align: center;
      margin-bottom: 16px;
    }
  }

  @media #{var.$small} {
    .modal {
      padding: 25px !important;
      padding-right: 15px !important;

      .close ::v-deep {
        right: 15px !important;
      }
      h1 {
        @include mixins.font-28px-38lh-Black;
      }
    }
  }
}

.delete-confirmation {
  .description {
    @include mixins.font-18px-24lh-Regular;
    margin-bottom: 48px;
    text-align: center;
  }

  .buttons {
    margin-top: 20px;
    display: flex;
    justify-content: space-around;
    .ui-button {
      height: 46px;
      flex-basis: 260px;
      flex-shrink: 2;
    }
    .accent {
      margin-left: 10px;
    }
  }

  @media #{var.$small-s} {
    .buttons {
      flex-direction: column;

      .ui-button {
        width: 100%;
        margin-bottom: 15px;
        flex-shrink: 0;
        flex-basis: unset;

        &:last-child {
          margin-left: 0;
        }
      }
    }
  }
}
</style>
