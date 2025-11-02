<template>
  <div class="verification-wrapper">
    <div class="verification">
      <h1>{{ $t('code_verify.label_header') }}</h1>
      <p class="verification--info">
        {{ $t('code_verify.label_login_email_info') }}
      </p>
      <span v-if="!showEmailUpdateForm" class="verification--phone-or-email">{{
        submittedLoginEmail
      }}</span>
      <form
        v-else
        class="verification--change-form"
        @submit.prevent="handleEmailChangeSubmit($v.emailVerification)"
      >
        <WMInput
          v-model.trim="$v.emailVerification.email.$model"
          :error="errors.fields.email"
        />
        <WMButton straight icon-class-name="fa-solid fa-pen fa-lg">
          <span style="margin-left: 5px">{{
            $t('code_verify.button_label_update_email')
          }}</span>
        </WMButton>
      </form>
      <Tip v-if="errors.general" class="verification__error" type="error">
        {{ errors.general }}
      </Tip>
      <hr />

      <h3 class="verification--question">
        {{ $t('code_verify.label_question_login_email') }}
      </h3>
      <WMButton
        straight
        color="accent"
        class="verification--button"
        icon-class-name="fa-solid fa-envelope fa-lg"
        @click.prevent="toggleEmailChangeForm"
      >
        <span style="margin-left: 5px">{{
          $t('code_verify.button_label_change_login_email')
        }}</span>
      </WMButton>
      <WMButton
        straight
        color="accent"
        class="verification--button"
        :disabled="timer > 0"
        :icon-class-name="timer > 0 ? '' : 'fa-solid fa-repeat fa-lg'"
        @click.prevent="resendEmailLogin($v.emailVerification)"
      >
        <span v-if="!timer" style="margin-left: 5px">{{
          $t('code_verify.button_label_resend_login_email')
        }}</span>
        <span v-else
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
  SetupContext
} from '@vue/composition-api';
import { Validation, validationMixin } from 'vuelidate';
import { required, email } from 'vuelidate/lib/validators';
import {
  prefixError,
  server,
  serverValidationMixin,
  useValidation,
  validationRules
} from '@/util/validation';
import Tip from '@/uikit/Tip.vue';
import { useResendTimer } from '@/util/hooks';
import { timeZero } from '@/util/filters';

export default defineComponent({
  components: {
    Tip
  },
  mixins: [validationMixin, serverValidationMixin],
  validations: {
    emailVerification: {
      email: {
        required,
        email,
        _email: server('_email')
      }
    }
  },
  props: {
    loginEmail: {
      type: Object,
      default: () => {}
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const emailVerification = ref({
      email: props.loginEmail.val
    });
    const { timer, startTimer } = useResendTimer(root);
    const { errors, serverErrors, validate } = useValidation();

    const submittedLoginEmail = ref<string>('');
    const showEmailUpdateForm = ref<boolean>(false);

    const handleEmailChangeSubmit = async (emailVerification: Validation) => {
      const email = emailVerification.$model.email.toLowerCase();
      const valid = validate(emailVerification);
      if (!valid) {
        return;
      }
      if (submittedLoginEmail.value === email) {
        errors.fields.email = validationRules.same;
        return;
      }

      try {
        await globalThis.$store.dispatch('authentication/login', email);
        showEmailUpdateForm.value = false;
        submittedLoginEmail.value = email;
        startTimer();
      } catch (error: any) {
        validate(emailVerification, prefixError('email', error));
      }
    };
    const resendEmailLogin = async (emailVerification: Validation) => {
      const email = emailVerification.$model.email.toLowerCase();

      await globalThis.$store.dispatch('authentication/login', email);
      // restarting the timer
      startTimer();
      showEmailUpdateForm.value = false;
    };

    const toggleEmailChangeForm = (): boolean =>
      (showEmailUpdateForm.value = !showEmailUpdateForm.value);

    watch(
      () => props.loginEmail,
      () => {
        if (!props.loginEmail.val) {
          globalThis.$router.replace({
            query: {
              ...root.$route.query,
              authPopup: undefined
            }
          });
        } else {
          submittedLoginEmail.value = props.loginEmail.val;
        }
      },
      { immediate: true }
    );

    return {
      emailVerification,
      errors,
      serverErrors,
      showEmailUpdateForm,
      submittedLoginEmail,
      timer,
      handleEmailChangeSubmit,
      resendEmailLogin,
      timeZero,
      toggleEmailChangeForm
    };
  }
});
</script>

<style lang="scss">
.verification {
  &__error {
    margin-bottom: 12px;
  }
}
</style>
