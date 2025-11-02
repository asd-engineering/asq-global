<template>
  <ModalPopup class="delete-coupon-modal" @close="$emit('close')">
    <div class="delete-coupon-modal-main">
      <h1 class="delete-coupon-modal-main-header">
        {{ $t('coupon.delete_coupon_modal.title') }}
      </h1>
      <p class="delete-coupon-modal-main-description">
        {{ $t('coupon.delete_coupon_modal.description') }}
      </p>
      <div class="delete-coupon-modal-main-buttons">
        <WMButton
          color="danger"
          small
          icon-class-name="fa-solid fa-trash fa-sm"
          @click="handleDeleteCoupon"
        >
          <span style="margin-left: 5px">
            {{ $t('coupon.button_delete') }}
          </span>
        </WMButton>
        <WMButton
          color="accent"
          small
          icon-class-name="fa-solid fa-arrow-left fa-sm"
          @click="$emit('close')"
        >
          <span style="margin-left: 5px">
            {{ $t('coupon.delete_coupon_modal.button_cancel') }}
          </span>
        </WMButton>
      </div>
    </div>
  </ModalPopup>
</template>

<script lang="ts">
import ModalPopup from '@/shared/components/ModalPopup.vue';
import { defineComponent } from '@vue/composition-api';
import { useDeactivateCouponMutation } from '@/generated-types/graphql.types';
import { useToast } from 'vue-toastification/composition';

export default defineComponent({
  name: 'DeleteCouponModal',
  components: {
    ModalPopup
  },
  props: {
    couponId: {
      type: Number,
      required: true
    }
  },
  setup(props, { emit, root }) {
    const { mutate } = useDeactivateCouponMutation({});
    const toast = useToast();

    const handleDeleteCoupon = (): void => {
      mutate({ couponId: props.couponId }).then(() => {
        toast.success(root.$i18n.t('coupon.toast_messages.coupon_deactivated'));
        emit('onDelete');
        emit('close');
      });
    };

    return {
      handleDeleteCoupon
    };
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.delete-coupon-modal ::v-deep {
  .modal {
    padding: 40px !important;
  }
  @media #{var.$small} {
    .modal {
      padding: 25px 30px !important;
    }
  }
}

.delete-coupon-modal-main {
  width: 300px;
  &-header {
    text-align: center;
  }
  &-description {
    text-align: center;
    margin-bottom: 28px;
    @include mixins.font-16px-22lh-Regular;
  }
  &-buttons {
    display: flex;
    justify-content: space-between;

    .ui-button {
      width: 140px;
    }
  }
}
@media #{var.$small-s} {
  .delete-coupon-modal-main {
    width: auto;
    &-buttons {
      flex-direction: column;

      .ui-button {
        width: 100% !important;

        &:first-child {
          margin-bottom: 16px;
        }
      }
    }
  }
}
</style>
