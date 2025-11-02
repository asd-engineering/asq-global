<template>
  <div class="coupon">
    <div v-if="coupon" class="coupon__activated">
      <span class="coupon__activated-title">{{
        $tc('coupon.already_activated', coupon.discount_percentage)
      }}</span>
      <WMButton
        data-gtm="deactivate_coupon_button"
        color="accent"
        class="deactivate_coupon_button"
        type="submit"
        straight
        icon-class-name="fa-solid fa-ban fa-lg"
        @click="handleRemoveCoupon"
      >
        <span style="margin-left: 5px">{{ $t('coupon.deactivate') }}</span>
      </WMButton>
    </div>
    <div v-else>
      <div class="coupon__title">
        <h3>{{ $t('coupon.coupon_block_title') }}</h3>
        <Popover>
          <div><i class="fa-solid fa-circle-question fa-lg" /></div>
          <div slot="content" class="coupon-question">
            {{ $t('coupon.question_mark') }}
          </div>
        </Popover>
      </div>
      <form class="coupon-form" @submit.prevent="onSubmit($v.form)">
        <WMInput
          v-model="$v.form.couponCode.$model"
          data-gtm="coupon_code_form_field"
          class="coupon-form-input"
          :placeholder="$t('coupon.coupon_input_placeholder')"
        />
        <WMButton
          data-gtm="apply_coupon_button"
          small
          color="primary"
          class="coupon-form-button"
          type="submit"
          icon-class-name="fa-solid fa-tag fa-lg"
          :disabled="$v.form.$invalid || spaceDisabled"
        >
          <span style="margin-left: 5px">{{ $t('coupon.apply') }}</span>
        </WMButton>
      </form>
    </div>
  </div>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  ref,
  watch,
  SetupContext
} from '@vue/composition-api';
import Popover from '@/components/Popover.vue';
import { Validation, validationMixin } from 'vuelidate';
import { required, maxLength } from 'vuelidate/lib/validators';
import { saveCurrentPath } from '@/util/utils';
import {
  useApplyCouponMutation,
  useRemoveCouponMutation,
  UserRoleState,
  Coupon
} from '@/generated-types/graphql.types';
import {
  useUserDetailsCompleted,
  UseUserDetailsCompletedType
} from '@/shared/composables/useUserDetailsCompleted';
import { ServerErrors } from '@/util/graphql';
import {
  PRE_SAVE_ACTION_TYPES,
  preSaveAction,
  resetPreSaveAction
} from '@/util/preSaveActions';
import { useToast } from 'vue-toastification/composition';

export default defineComponent({
  components: {
    Popover
  },
  mixins: [validationMixin],
  validations: {
    form: {
      couponCode: {
        required,
        maxLength: maxLength(50)
      }
    }
  },
  props: {
    spaceId: {
      type: Number,
      default: null
    },
    spaceDisabled: {
      type: Boolean,
      default: false
    },
    coupon: {
      type: Object as () => Coupon | null,
      default: null
    },
    forceApply: {
      type: Boolean,
      default: false
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const toast = useToast();
    const form = ref({
      couponCode: ''
    });
    const couponCode = ref<string>('');
    const mq = computed(() => root.$mq);
    const { performAccountFlowAction }: UseUserDetailsCompletedType =
      useUserDetailsCompleted(root);
    const { mutate } = useApplyCouponMutation({});
    const { mutate: removeCoupon } = useRemoveCouponMutation({});

    const applyCoupon = () => {
      return () => {
        mutate({
          code: couponCode.value,
          spaceId: props.spaceId
        })
          .then(res => {
            const coupon = res?.data?.apply_coupon;
            emit('onCouponAction', coupon);
            toast.success(root.$i18n.t('coupon.applied'));
          })
          .catch(({ graphQLErrors }) => {
            const error = ServerErrors.extractGQLError(graphQLErrors);
            if (error?.error?.status_code === 429) {
              toast.error(root.$tc(`common.errors.${error?.error?.key}`, error.meta?.cooldown_left));
            } else {
              toast.error(root.$tc(`common.errors.${error?.error?.key}`));
            }
          });
      };
    };

    const handleRemoveCoupon = () => {
      if (!props.coupon) return;

      removeCoupon({ couponId: props.coupon.coupon_id }).then(() => {
        emit('onCouponAction');
        toast.success(root.$i18n.t('coupon.deactivated'));
      });
    };

    const onSubmit = (form?: Validation) => {
      couponCode.value = form?.$model.couponCode;

      if (performAccountFlowAction.value) {
        preSaveAction({
          type: PRE_SAVE_ACTION_TYPES.COUPON_CODE,
          couponCode: couponCode.value
        });

        saveCurrentPath(root.$route.fullPath.slice(1));
        performAccountFlowAction.value(UserRoleState.Booker);
        return;
      }

      applyCoupon()();
      if (form) form.$model.couponCode = '';
    };

    watch(
      () => props.forceApply,
      (newVal, oldVal) => {
        if (newVal && newVal !== oldVal) {
          const preSavedCouponCode = localStorage.getItem('preSavedCouponCode');
          if (preSavedCouponCode) {
            couponCode.value = preSavedCouponCode;
            applyCoupon()();

            resetPreSaveAction();
          }
        }
      },
      { immediate: true }
    );

    return {
      form,
      mq,
      handleRemoveCoupon,
      onSubmit
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.coupon {
  @include mixins.flex-column-center;
  padding: 15px;
  border: var.$border-1-dark-4;
  border-radius: 4px;
  width: 100%;
  margin-bottom: 10px;

  &__activated {
    @include mixins.flex-column-center;
    &-title {
      @include mixins.font-16px-22lh-Regular;
      color: var.$red-1;
      text-align: center;
      width: 100%;
    }
    .deactivate_coupon_button::v-deep {
      margin: 15px;
      @include mixins.font-16px-22lh-Medium;
    }
  }

  &__title {
    display: flex;
    align-items: center;
    justify-content: center;

    i {
      color: var.$blue-1;
    }

    h3 {
      @include mixins.font-16px-22lh-Medium;
      padding: 0 16px;
    }

    .coupon-question {
      z-index: 9999;
      width: 200px;
      background-color: var.$white;
      box-shadow: var.$shadow-dark-2;
      border-radius: 4px;
      padding: 14px;
      color: var.$dark-1;
    }
  }

  &-form {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin: 15px 10px;

    &-input {
      width: 100%;
      position: relative;
    }
    &-button {
      height: 50px !important;
      position: relative;
      margin-left: 10px;
      width: calc(40% - 10px) !important;
      min-width: 125px;
    }
  }
}
</style>
