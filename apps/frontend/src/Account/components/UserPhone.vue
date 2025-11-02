<template>
  <div class="account-block phone-section">
    <PhoneNumber
      v-model="lockedPhoneNum"
      :label="$t('profile.account_page.phone')"
      disabled
      :append="verified ? $t('profile.account_page.verified') : ''"
    />
    <div
      v-if="isPhoneLocked && !isPhoneVerificationMode"
      class="update-control"
    >
      <WMButton
        data-gtm="update_user_phone_number_button"
        color="accent"
        :small="true"
        icon-class-name="fa-solid fa-mobile-screen fa-xs"
        @click="onUnlockPhone"
      >
        <span style="margin-left: 5px">{{
          $t('profile.account_page.change_phone_number')
        }}</span>
      </WMButton>
      <WMButton
        v-if="value && !verified"
        data-gtm="verify_user_phone_button"
        class="with-left-margin"
        color="accent"
        :small="true"
        icon-class-name="fa-solid fa-check fa-xs"
        @click="onVerifyPhone"
      >
        <span style="margin-left: 5px">{{
          $t('code_verify.button_label_phone_verify')
        }}</span>
      </WMButton>
    </div>

    <PhoneNumber
      v-if="!isPhoneLocked"
      v-model="newPhoneNum"
      :label="$t('profile.account_page.new_phone_number')"
      :error="errors.newPhoneError.text"
      mobile
    />
    <div v-if="!isPhoneLocked" class="update-control">
      <WMButton
        data-gtm="cancel_user_phone_verification_button"
        color="accent"
        :small="true"
        icon-class-name="fa-solid fa-xmark fa-xs"
        @click="onCancelPhone"
      >
        <span style="margin-left: 5px">{{ $t('common.cancel') }}</span>
      </WMButton>
      <WMButton
        v-if="newPhoneNum && newPhoneNum.formatted_number"
        :small="true"
        icon-class-name="fa-solid fa-check fa-xs"
        @click="onUpdatePhone"
      >
        <span style="margin-left: 5px">{{
          $t('profile.account_page.update_phone_number')
        }}</span>
      </WMButton>
    </div>
    <div v-if="isPhoneVerificationMode" class="verification">
      <span class="verification-label">
        {{ $t('profile.account_page.phone_verification') }}
      </span>
      <WMInput
        v-model="newPhoneNum.formatted_number"
        data-gtm="user_new_phone_number_input"
        :label="$t('profile.account_page.new_phone_number')"
        required
        disabled
      />
      <WMInput
        v-model="phoneVerificationCode"
        :label="$t('profile.account_page.phone_code')"
        :error="errors.verificationError.text"
        required
        :max-length="4"
        :placeholder="
          $t('profile.account_page.phone_code_placeholder')
        "
        input-type="digits"
      />
      <WMButton
        v-if="phoneVerificationCode && phoneVerificationCode.length === 4"
        data-gtm="check_user_phone_number_button"
        class="check-phone-verification-button"
        :small="true"
        icon-class-name="fa-solid fa-check fa-xs"
        @click="onCheckPhoneVerificationCode"
      >
        <span style="margin-left: 5px">{{ $t('common.update') }}</span>
      </WMButton>
      <WMButton
        class="accent no-left-margin"
        :small="true"
        icon-class-name="fa-solid fa-mobile-screen fa-xs"
        @click="onUnlockPhone"
      >
        <span style="margin-left: 5px">{{
          $t('profile.account_page.change_phone_number')
        }}</span>
      </WMButton>
      <WMButton
        data-gtm="resend_phone_number_verification_code_button"
        class="accent no-left-margin"
        :small="true"
        :disabled="timer > 0"
        icon-class-name="fa-solid fa-repeat fa-xs"
        @click="onUpdatePhone"
      >
        <span v-if="!timer" style="margin-left: 5px">
          {{ $t('profile.account_page.resend_code') }}
        </span>
        <span v-else style="margin-left: 5px"
          >{{ $t('code_verify.button_label_resend_timer') }} 00:{{
            timeZero(timer)
          }}</span
        >
      </WMButton>
    </div>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  watch,
  reactive,
  SetupContext
} from '@vue/composition-api';
import { ServerErrors } from '@/util/graphql';
import { withAuthMutationHook } from '@/util/hooks';
import { useUpdateUserStateMutation } from '@/generated-types/graphql.types';
import PhoneNumber from '@/uikit/PhoneNumber';
import { toCamelCase } from '@/util/transform';
import { useResendTimer } from '@/util/hooks';
import { timeZero } from '@/util/filters';
import { Undefined } from '@/typings/global';

const updateProfile = withAuthMutationHook(useUpdateUserStateMutation);

type UserPhoneError = {
  key: string;
  text: string;
};

type UserPhoneErrors = {
  newPhoneError: UserPhoneError;
  verificationError: UserPhoneError;
};

export default defineComponent({
  components: {
    PhoneNumber
  },
  props: {
    value: {
      type: [Object, String],
      default: ''
    },
    verified: {
      type: Boolean,
      default: false
    },
    savingPhone: {
      type: Boolean,
      default: false
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const errors = reactive<UserPhoneErrors>({
      newPhoneError: { key: 'phone.validation', text: '' },
      verificationError: {
        key: 'invalid_verification_code',
        text: ''
      }
    });
    const isPhoneLocked = ref<boolean>(true);
    const lockedPhoneNum = ref<any>('');
    const isPhoneVerificationMode = ref<boolean>(false);
    const newPhoneNum = ref<any>({});
    const phoneVerificationCode = ref<Undefined<string>>(undefined);

    const { mutate } = updateProfile({ clientId: 'legacy' });

    const { timer, startTimer } = useResendTimer(root);

    /**
     * Watching value changes to update locked phone number
     */
    watch(
      () => props.value,
      () => {
        if (props.value) {
          lockedPhoneNum.value = props.value;
        }
      },
      { immediate: true }
    );

    /**
     * Watching user locale changes to update the error text
     */
    watch(
      () => globalThis.$i18n.locale,
      () => {
        errors.newPhoneError.text = errors.newPhoneError.text
          ? root.$i18n.t(`common.errors.${errors.newPhoneError.key}`).toString()
          : '';
        errors.verificationError.text = errors.verificationError.text
          ? root.$i18n
              .t(`common.errors.${errors.verificationError.key}`)
              .toString()
          : '';
      },
      { immediate: true }
    );

    /**
     * Unlock phone to reset
     */
    const onUnlockPhone = (): void => {
      isPhoneLocked.value = false;
      isPhoneVerificationMode.value = false;
    };

    /**
     * Sending resend verification mutation
     */
    const onVerifyPhone = async (): Promise<void> => {
      newPhoneNum.value.formatted_number = props.value;
      startTimer();
      globalThis.$store
        .dispatch('$_app/resendVerification', 'phone')
        .then(() => {
          isPhoneLocked.value = true;
          isPhoneVerificationMode.value = true;
        })
        .catch(() => {
          errors.verificationError.key = 'something_wrong';
          errors.verificationError.text = root
            .$t(`common.errors.${errors.verificationError.key}`)
            .toString();
        });
    };

    /**
     * Cancel update phone number
     */
    const onCancelPhone = (): void => {
      isPhoneLocked.value = true;
      newPhoneNum.value = {};
      errors.newPhoneError.text = ''; // Reset the phone validation form error
      errors.verificationError.text = ''; // Reset the code validation form error
    };

    /**
     * Updating phone number
     */
    const onUpdatePhone = (): void => {
      emit('onSavingPhone', true);
      startTimer();
      errors.newPhoneError.text = '';
      errors.verificationError.text = '';
      phoneVerificationCode.value = '';
      mutate({ profile: { phone: toCamelCase(newPhoneNum.value) } })
        .then(() => {
          isPhoneLocked.value = true;
          isPhoneVerificationMode.value = true;
          errors.newPhoneError.text = '';
          emit('onSavingPhone', false);
        })
        .catch(({ graphQLErrors }) => {
          if (graphQLErrors) {
            const error = ServerErrors.extractGQLError(graphQLErrors);

            if (error?.phone?.error?.key) {
              errors.newPhoneError.key = error?.phone?.error?.key;
            }
            errors.newPhoneError.text = root
              .$t(`common.errors.${errors.newPhoneError.key}`)
              .toString();
          }
        });
    };

    /**
     * check phone verification code
     *
     * check response from backend
     * reset phone number
     * update phone after verification
     */
    const onCheckPhoneVerificationCode = (): void => {
      emit('onSavingPhone', true);
      globalThis.$store
        .dispatch('authentication/verifyPhoneCode', phoneVerificationCode.value)
        .then(() => {
          lockedPhoneNum.value = newPhoneNum.value;
          emit('onPhoneSaved');
          isPhoneVerificationMode.value = false;
        })
        .catch(() => {
          errors.verificationError.text = root
            .$t(`common.errors.${errors.verificationError.key}`)
            .toString();
          emit('onPhoneSavingError');
        });
    };

    return {
      errors,
      isPhoneLocked,
      isPhoneVerificationMode,
      lockedPhoneNum,
      newPhoneNum,
      phoneVerificationCode,
      timer,
      onCancelPhone,
      onCheckPhoneVerificationCode,
      onUnlockPhone,
      onUpdatePhone,
      onVerifyPhone,
      timeZero
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.phone-section {
  @media #{var.$small-s} {
    ::v-deep .form-input {
      .input-group {
        .append {
          bottom: calc(100% + 10px) !important;
          right: 0 !important;
        }
      }
    }
  }
}

.check-phone-verification-button {
  margin-top: 12px;
  margin-left: 0 !important;
}
</style>
