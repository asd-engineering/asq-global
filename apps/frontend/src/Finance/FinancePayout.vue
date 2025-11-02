<template>
  <section class="finance-payout">
    <form class="finance-payout-form">
      <WMInput
        v-model.trim="$v.payout.bank_ascription.$model"
        data-gtm="finance_iban_name_input"
        class="finance-payout__field finance_iban_name"
        required
        :disabled="!isUpdateAllowed || verified"
        :label="$t('profile.payout_page.name_associated')"
        :error="errors.fields.bank_ascription"
      />
      <WMInput
        v-model.trim="$v.payout.iban.$model"
        data-gtm="finance_iban_number_input"
        class="finance-payout__field finance_iban_number"
        required
        :disabled="!isUpdateAllowed || verified"
        :label="$t('profile.payout_page.iban_number')"
        :error="errors.fields.iban"
      >
        <template slot="label">
          <Label v-if="verified" style="margin-left: 10px" color="green">{{
            $t('profile.account_page.verified')
          }}</Label>
        </template>
        <!--eslint-disable-->
      </WMInput>
      <!--eslint-enable-->
      <Tip v-if="errors.general" class="finance-payout__error" type="error">
        {{ errors.general }}
      </Tip>
      <p class="finance-payout__info">
        {{ $t('profile.payout_page.iban_verification') }}
      </p>
      <div v-if="isUpdateAllowed">
        <div v-if="verified" class="actions">
          <WMButton
            data-gtm="finance_update_iban_button"
            color="accent"
            icon-class-name="fa-solid fa-pen fa-lg"
            @click.prevent="changeMode = true"
          >
            <span style="margin-left: 5px">{{
              $t('profile.payout_page.change_bank_details')
            }}</span>
          </WMButton>
          <router-link :to="useGetLocalizedPath('vendor/spaces')">
            <WMButton icon-class-name="fa-solid fa-list fa-lg">
              <span style="margin-left: 5px">
                {{ $t('profile.payout_page.spaces_button') }}
              </span>
            </WMButton>
          </router-link>
        </div>
        <div v-else class="actions">
          <WMButton
            data-gtm="finance_verify_iban_button"
            :loading="loading"
            color="accent"
            icon-class-name="fa-solid fa-check fa-lg"
            @click.prevent="handleSubmit($v.payout)"
          >
            <span style="margin-left: 5px">{{
              $t('profile.payout_page.validate')
            }}</span>
          </WMButton>
          <WMButton
            color="danger"
            icon-class-name="fa-solid fa-xmark fa-lg"
            @click.prevent="onIbanVerificationCancel"
          >
            <span style="margin-left: 5px">{{ $t('common.cancel') }}</span>
          </WMButton>
        </div>
      </div>
    </form>
  </section>
</template>

<script lang="ts">
import {
  defineComponent,
  computed,
  ref,
  onMounted,
  watch
} from '@vue/composition-api';
import { validationMixin, Validation } from 'vuelidate';
import { required } from 'vuelidate/lib/validators';
import { ServerErrors } from '@/util/graphql';
import Label from '@/uikit/Label.vue';
import Tip from '@/uikit/Tip.vue';
import {
  serverValidationMixin,
  server,
  useValidation
} from '@/util/validation';
import {
  useValidateOrganizationMutation,
  useOrganizationBankQuery,
  useOrganizationQuery,
  OrganizationBankDocument,
  RoleType
} from '@/generated-types/graphql.types';
import { withAuthQueryHook } from '@/util/hooks';
import { IBAN } from '@/Finance/utils/validations';
import { useGetLocalizedPath } from '@/util/globalHelpers';

const useOrganization = withAuthQueryHook(useOrganizationQuery);

export default defineComponent({
  components: {
    Label,
    Tip
  },
  mixins: [validationMixin, serverValidationMixin],
  validations: {
    payout: {
      bank_ascription: {
        required,
        bank_ascription: server('bank_ascription')
      },
      iban: {
        required,
        IBAN,
        iban: server('iban')
      }
    }
  },
  setup() {
    const payout = ref({
      bank_ascription: '',
      iban: ''
    });
    const changeMode = ref<boolean>(false);
    const { errors, validate, serverErrors } = useValidation();
    const { result: organizationResult } = useOrganization(
      {},
      { clientId: 'legacy' }
    );
    const { result: organizationBank } = useOrganizationBankQuery();
    const user = computed<any>(() => globalThis.$store.getters['$_app/user']);
    const isUpdateAllowed = computed(
      () => user.value?.role_type !== RoleType.VenueManager
    );
    const information = computed(
      () => organizationBank?.value?.fetch_iban_details
    );
    const organization = computed(
      () => organizationResult?.value?.viewerApiKey?.getApiOrganisation
    );
    const verified = computed<boolean>(
      () => information?.value?.is_active && !changeMode.value
    );
    const { mutate, loading } = useValidateOrganizationMutation();
    const handleSubmit = async (payoutForm: Validation) => {
      try {
        const valid = validate(payoutForm);
        if (!valid) {
          return;
        }

        await mutate(payoutForm.$model, {
          refetchQueries: [{ query: OrganizationBankDocument }]
        })
          .then(() => {
            changeMode.value = false;
          })
          .catch(({ graphQLErrors }) => {
            if (graphQLErrors) {
              const graphQLError = ServerErrors.extractGQLError(graphQLErrors);
              const errorKey = Object.values(graphQLError)[0].key;
              const error = `common.errors.${errorKey}`;
              errors.general = globalThis.$i18n.t(error);
            }
          });
      } catch (error) {
        validate(payoutForm, error);
      }
    };

    const onIbanVerificationCancel = (): void => {
      changeMode.value = false;
      errors.general = '';
      errors.fields.bank_ascription = '';
      errors.fields.iban = '';
      payout.value.bank_ascription =
        information.value?.bank_ascription ||
        organization.value?.organisationName;
      payout.value.iban = information.value?.iban;
    };

    watch(
      () => information.value,
      () => {
        payout.value.bank_ascription =
          information.value?.bank_ascription || payout.value?.bank_ascription;
        payout.value.iban = information.value?.iban || payout.value?.iban;
      },
      { immediate: true }
    );

    watch(
      () => organization.value,
      () => {
        if (!payout.value?.bank_ascription) {
          payout.value.bank_ascription = organization.value?.organisationName;
        }
      },
      { immediate: true }
    );

    onMounted(() => {
      payout.value.bank_ascription =
        information.value?.bank_ascription ||
        organization.value?.organisationName;
      payout.value.iban = information.value?.iban;
    });

    return {
      changeMode,
      errors,
      information,
      isUpdateAllowed,
      loading,
      organization,
      payout,
      serverErrors,
      verified,
      handleSubmit,
      onIbanVerificationCancel,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';

.finance-payout {
  &-form {
    max-width: 400px;
    margin: 0 auto;

    .actions {
      display: flex;
      justify-content: space-between;
    }
  }
  &__error {
    margin-bottom: 12px;
  }
  &__field {
    margin-bottom: 12px;
  }
  &__info {
    margin-top: 10px;
    margin-bottom: 24px;
    color: var.$blue-1;
  }
}
</style>
