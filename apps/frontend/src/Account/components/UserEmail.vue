<template>
  <div class="account-block email-section">
    <WMInput
      :value="value"
      :label="$t('profile.account_page.email_address')"
      required
      disabled
      :append="verified ? $t('profile.account_page.verified') : ''"
      @input="$emit('input', $event.target.value)"
    />
    <WMButton
      v-if="isEmailLocked && !isEmailVerificationMode"
      data-gtm="update_user_email_button"
      color="accent"
      :small="true"
      icon-class-name="fa-solid fa-envelope fa-xs"
      @click="onUnlockEmail"
    >
      <span style="margin-left: 5px">{{
        $t('profile.account_page.change_email')
      }}</span>
    </WMButton>
    <WMInput
      v-if="!isEmailLocked"
      v-model="currentEmail"
      data-gtm="account_form_current_user_email_input"
      :label="$t('profile.account_page.current_email')"
      :error="errors.oldEmail"
      required
      class="top-border"
      @blur="checkOldEmail"
    />
    <WMInput
      v-if="!isEmailLocked"
      v-model="newEmail"
      data-gtm="account_form_new_user_email_input"
      :label="$t('profile.account_page.new_email')"
      :error="errors.newEmail"
      required
      input-type="email"
      @blur="checkNewEmail"
    />
    <div class="update-control">
      <WMButton
        v-if="!isEmailLocked"
        data-gtm="account_form_cancel_email_update_button"
        color="accent"
        :small="true"
        icon-class-name="fa-solid fa-xmark fa-xs"
        @click="onCancelEmail"
      >
        <span style="margin-left: 5px">{{ $t('common.cancel') }}</span>
      </WMButton>
      <WMButton
        v-if="!isEmailLocked && !!newEmail && currentEmail === value"
        data-gtm="account_form_update_email_button"
        :small="true"
        icon-class-name="fa-solid fa-envelope fa-xs"
        @click="onUpdateEmail"
      >
        <span style="margin-left: 5px">{{
          $t('profile.account_page.update_email')
        }}</span>
      </WMButton>
    </div>
    <div v-if="isEmailVerificationMode" class="verification">
      <span class="verification-label">
        {{ $t('profile.account_page.email_verification') }}
      </span>
      <WMInput
        v-model="newEmail"
        :label="$t('profile.account_page.new_email')"
        required
        disabled
      />
      <WMButton
        :small="true"
        class="no-left-margin"
        icon-class-name="fa-solid fa-envelope fa-xs"
        @click="onUnlockEmail"
      >
        <span style="margin-left: 5px">{{
          $t('profile.account_page.change_email')
        }}</span>
      </WMButton>
      <WMButton
        data-gtm="account_form_resend_email_verification_button"
        :small="true"
        class="no-left-margin"
        icon-class-name="fa-solid fa-repeat fa-xs"
        @click="onUpdateEmail"
      >
        <span style="margin-left: 5px">{{
          $t('profile.account_page.resend_link')
        }}</span>
      </WMButton>
    </div>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  reactive,
  SetupContext
} from '@vue/composition-api';

type UserEmailErrors = {
  oldEmail: string;
  newEmail: string;
};

export default defineComponent({
  props: {
    value: {
      type: [Object, String],
      default: ''
    },
    verified: {
      type: Boolean,
      default: false
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const lockedEmailAddr = ref<string>('');
    const isEmailLocked = ref<boolean>(true);
    const isEmailVerificationMode = ref<boolean>(false);
    const currentEmail = ref<string>('');
    const newEmail = ref<string>('');

    const errors = reactive<UserEmailErrors>({
      oldEmail: '',
      newEmail: ''
    });

    /**
     * unlock email to reset
     */
    const onUnlockEmail = (): void => {
      isEmailLocked.value = false;
      isEmailVerificationMode.value = false;
    };

    /**
     * cancel email to reset
     */
    const onCancelEmail = (): void => {
      isEmailLocked.value = true;
      currentEmail.value = '';
      newEmail.value = '';
      errors.oldEmail = '';
      errors.newEmail = '';
    };

    /**
     * Sending request to update email
     */
    const onUpdateEmail = (): void => {
      if (currentEmail.value === props.value) {
        updateUser({ email: newEmail.value })
          .then(() => {
            isEmailLocked.value = true;
            isEmailVerificationMode.value = true;
            errors.newEmail = '';
          })
          .catch(err => {
            errors.newEmail = root
              .$t(`common.errors.${err?.data?.key || 'email_invalid'}`)
              .toString();
          });
      }
    };

    const updateUser = (userData: Object): any => {
      return globalThis.$store.dispatch('$_app/updateUser', userData);
    };

    const checkOldEmail = (event): void => {
      const enteredCurrentEmail = event.target.value;
      if (enteredCurrentEmail !== props.value) {
        errors.oldEmail = root
          .$t('common.errors.email.invalid_old_email')
          .toString();
      } else {
        errors.oldEmail = '';
      }
    };

    const checkNewEmail = (event): void => {
      const enteredNewEmail = event.target.value;
      if (enteredNewEmail === props.value) {
        errors.newEmail = root
          .$t('common.errors.email.invalid_new_email')
          .toString();
      } else {
        errors.newEmail = '';
      }
    };

    return {
      currentEmail,
      errors,
      isEmailLocked,
      isEmailVerificationMode,
      lockedEmailAddr,
      newEmail,
      checkNewEmail,
      checkOldEmail,
      onCancelEmail,
      onUnlockEmail,
      onUpdateEmail
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.email-section {
  @media #{var.$small-s} {
    ::v-deep .form-input {
      .input-group {
        .append {
          bottom: calc(100% + 10px);
          right: 0;
        }
      }
    }
  }
}
</style>
