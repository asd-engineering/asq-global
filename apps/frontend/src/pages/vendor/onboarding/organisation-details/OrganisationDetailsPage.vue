<template>
  <div>
    <PageLoadingBar v-if="!user" />
    <OrganisationCreated
      v-if="
        organisation &&
        organisation.id &&
        !isProfilePage &&
        !state.resultPopupVisible
      "
    />
    <div
      v-else-if="user"
      :class="{
        column: !$route.meta.embed,
        'is-6': !$route.meta.embed,
        'organisation-details': true,
        full: $route.meta.embed
      }"
    >
      <div
        v-if="form.organisationRating !== null"
        class="organisation-details-rating"
      >
        <div class="organisation-details-rating-title">
          <h1>
            {{
              $t('onboarding.organisation_details.organisation_rating.title')
            }}
          </h1>
          <Popover :offset="[78, -140]">
            <div><i class="fa-solid fa-circle-question fa-sm" /></div>
            <div slot="content" class="wrapper">
              <div
                class="popover-content"
                v-html="
                  $t(
                    'onboarding.organisation_details.organisation_rating.popover_text'
                  )
                "
              />
            </div>
          </Popover>
        </div>
        <OrganisationRating :organisation-rating="form.organisationRating" />
      </div>
      <div v-if="!isProfilePage" class="organisation-details-rating-header">
        <h1 class="organisation-details-rating-header-label">
          {{ $t('onboarding.organisation_details.label_header') }}
        </h1>
        <h2 class="switcher">
          {{ $t('onboarding.organisation_details.switch_to_booker') }}
          <i class="fa-solid fa-arrow-right-arrow-left fa-2xs" />
          <span
            style="margin-left: 5px"
            class="switcher--role"
            @click="switchToBooker"
            >{{ $t('common.booker') }}</span
          >
        </h2>
      </div>
      <form @submit.prevent>
        <AddressProvider
          v-if="address"
          data-gtm="organisation_details_form_address_input"
          :company-name="address"
          @loaded="setCompaniesSuggestions"
        />
        <WMInput
          v-model="form.name"
          data-gtm="organisation_details_form_name_input"
          :disabled="!isUpdateAllowed"
          required
          :label="
            $t(
              'onboarding.organisation_details.input_label_organisation_name'
            )
          "
          :placeholder="
            $t(
              'onboarding.organisation_details.input_placeholder_organisation_name'
            )
          "
          :no-results="
            $t(
              'onboarding.organisation_details.input_placeholder_no_results'
            )
          "
          :autocomplete="companiesSuggestions"
          :error="form.errors('name')"
          @blur="onOrganisationNameFocusOff"
          @focus="onOrganisationNameFocusOn"
          @input="onAddressInput"
          @autocompleteSelected="addressAutocompleteSelected"
          @autocompleteDeselected="
            val => (companiesSuggestions[val].selected = false)
          "
        />
        <WMInput
          v-if="form.coc"
          v-model.trim="form.coc"
          data-gtm="organisation_details_form_kvk_input"
          disabled
          :label="
            $t(
              'onboarding.organisation_details.input_label_coc_number'
            )
          "
          :placeholder="
            $t(
              'onboarding.organisation_details.input_placeholder_coc_number'
            )
          "
          :error="form.errors('coc', 'organisationAddress')"
          :input-type="'number'"
          :max-length="9"
        />
        <WMInput
          v-if="form.organisationAddress"
          v-model.trim="form.organisationAddress"
          data-gtm="organisation_details_form_org_address_input"
          disabled
          :label="
            $t(
              'onboarding.organisation_details.input_label_organisation_address'
            )
          "
        />
        <WMInput
          v-if="form.coc"
          id="vatNumber"
          v-mask="'NL#########B##'"
          data-gtm="organisation_details_form_btw_input"
          :value="
            form.vatNumber ? form.vatNumber.toUpperCase() : form.vatNumber
          "
          :disabled="!isUpdateAllowed"
          :label="
            $t(
              'onboarding.organisation_details.input_label_vat_number'
            )
          "
          :placeholder="
            $t(
              'onboarding.organisation_details.input_placeholder_vat_number'
            )
          "
          :error="form.errors('vatNumber') || vatErr"
          :max-length="14"
          required
          @input="val => (form.vatNumber = val)"
        />
        <FormSelect
          v-model.trim="form.vatRate"
          :placeholder="
            $t(
              'onboarding.organisation_details.input_placeholder_vat_rate'
            )
          "
          :disabled="!isUpdateAllowed"
          :options="vatRates"
          :error="form.errors('vatRate')"
          :label="
            $t(
              'onboarding.organisation_details.select_label_vat_rate'
            )
          "
          required
        />
        <AddressAutocomplete
          id="financePlaceId"
          v-if="form.organisationAddress"
          :form="form"
          :inline="false"
          entity="organisation"
          field-name="financeAddress"
          :disabled="!isUpdateAllowed || state.sameAddress"
          :show-sugestions="isUpdateAllowed || !state.sameAddress"
          @change="organisationAddressChange"
          @addressChange="updatedOrgAddress"
          @clear="() => (form.financePlaceId = '')"
          @setAddress="setupAddress"
        />
        <FormCheckbox
          v-if="form.organisationAddress"
          v-model="state.sameAddress"
          :disabled="!isUpdateAllowed"
        >
          <span>
            {{
              $t(
                'onboarding.organisation_details.checkbox_label_same_as_organisation_address'
              )
            }}
          </span>
        </FormCheckbox>
        <WMInput
          v-model.trim="form.financeEmail"
          data-gtm="organisation_details_form_finance_email_input"
          required
          :disabled="!isUpdateAllowed || state.sameEmail"
          :label="
            $t(
              'onboarding.organisation_details.input_label_finance_email'
            )
          "
          :placeholder="
            $t(
              'onboarding.organisation_details.input_placeholder_finance_email'
            )
          "
          :error="form.errors('financeEmail')"
        />
        <FormCheckbox
          v-model="state.sameEmail"
          :disabled="!isUpdateAllowed"
          class="email-checkbox"
          @click="onSameEmailClick"
        >
          {{
            $t(
              'onboarding.organisation_details.checkbox_label_same_as_account_email'
            )
          }}
        </FormCheckbox>
        <WMButton
          v-if="!isProfilePage"
          data-gtm="organisation_details_form_continue_button"
          :disabled="!isContinueButtonDisabled"
          class="main-button"
          :icon-class-name="`${
            !isContinueButtonDisabled ? '' : 'fa-solid fa-arrow-right fa-lg'
          }`"
          @click="nextPage"
        >
          <span style="margin-left: 5px">{{
            $t('onboarding.organisation_details.button_label_primary')
          }}</span>
        </WMButton>
      </form>
      <ResultPopup
        v-if="state.resultPopupVisible"
        v-scroll-lock="state.resultPopupVisible"
        @create="createVenue"
        @close="closeResultPopup"
      />
    </div>
    <SaveFooter
      v-if="onProfilePage"
      :on-save="onSaveChanges"
      :on-close="onClose"
      :is-changed="isSettingsChanged"
      :is-saved="isChangesSaved"
      :on-revert="onRevert"
    />
  </div>
</template>

<script lang="ts">
import Vue from 'vue';
import {
  defineComponent,
  ref,
  computed,
  reactive,
  watch,
  SetupContext
} from '@vue/composition-api';
import { cloneDeep } from 'lodash';
import { searchAddressByCoC } from '@/shared/api-modules/vendor.api';
import FormCheckbox from '@/shared/components/form/FormCheckbox.vue';
import FormSelect from '@/shared/components/form/FormSelect.vue';
import ResultPopup from '@/pages/vendor/onboarding/organisation-details/ResultPopup.vue';
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import { debounce } from '@/util/utils';
import asyncPageMixin from '@/mixins/asyncPage';
import PageLoadingBar from '@/shared/components/PageLoadingBar.vue';
import SaveFooter from '@/pages/profile/components/SaveFooter.vue';
import AddressProvider from '@/Account/components/AddressProvider.vue';
import AddressAutocomplete from '@/components/AddressAutocomplete.vue';
import Popover from '@/components/Popover.vue';
import OrganisationRating from '@/components/OrganisationRating.vue';
import { withAuthMutationHook } from '@/util/hooks';
import {
  useUpdateUserStateMutation,
  useUpdateOrganisationMutation,
  UserRoleState,
  RoleType,
  useGetPlaceGeocodeQuery,
  GetPlaceGeocodeQuery,
  GetPlaceGeocodeQueryVariables
} from '@/generated-types/graphql.types';
import { SearchRoutes } from '@/Search/search.const';
import OrganisationDetailsForm from '@/pages/vendor/onboarding/organisation-details/forms/OrganisationDetailsForm';
import OrganisationCreated from '@/pages/vendor/onboarding/organisation-details/OrganisationCreated.vue';
import { camelCase } from 'change-case';
import { toCamelCase } from '@/util/transform';
import EventBus from '@/shared/services/eventBus';
import i18n from '@/i18n/i18n-setup';
import { VAT_RATES } from '@/shared/const';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { Undefined } from '@/typings/global';
import { ApolloQueryResult } from 'apollo-client/core/types';
import {
  UseQueryReturn,
  UseQueryOptions
} from '@vue/apollo-composable/dist/useQuery';

const updateProfile = withAuthMutationHook(useUpdateUserStateMutation);
const updateOrganisation = withAuthMutationHook(useUpdateOrganisationMutation);
const vatRates: { label: string; value: string }[] = [
  {
    label: i18n.t('onboarding.organisation_details.select_option_vat_21'),
    value: VAT_RATES.TWENTY_ONE
  },
  {
    label: i18n.t('onboarding.organisation_details.select_option_vat_9'),
    value: VAT_RATES.NINE
  },
  {
    label: i18n.t('onboarding.organisation_details.select_option_vat_none'),
    value: VAT_RATES.NONE
  }
];

export default defineComponent({
  components: {
    FormCheckbox,
    FormSelect,
    ResultPopup,
    PageLoadingBar,
    SaveFooter,
    AddressProvider,
    OrganisationCreated,
    OrganisationRating,
    AddressAutocomplete,
    Popover
  },
  mixins: [asyncPageMixin],
  props: {
    // TODO: Check this logic
    isProfilePage: {
      type: Boolean,
      default: false
    }
  },
  setup(_: unknown, context: SetupContext) {
    const { root } = context;

    const form = ref<any>(new OrganisationDetailsForm());
    const formLoaded = ref<any>({});
    const onProfilePage = computed<Undefined<boolean>>(() =>
      root.$route.name?.includes('profile-organisation')
    );
    const companiesSuggestions = ref<null | any>([]);
    const address = ref<string>('');
    const state = reactive({
      isSaving: false,
      isInformingOrgUpdated: false,
      sameAddress: true,
      sameEmail: false,
      companiesSuggestions: false,
      resultPopupVisible: false,
      organisationNameInputCompleted: true
    });
    const vatErr = ref<string>('');
    const isContinueButtonDisabled = computed<boolean>(
      () =>
        !!form.value?.coc &&
        form.value?.vatRate !== null &&
        form.value?.organisationAddress &&
        form.value?.financeAddress
    );

    const getPlaceGeocodeQueryVariables =
      reactive<GetPlaceGeocodeQueryVariables>({
        address: ''
      });
    const getPlaceGeocodeQueryOptions = reactive<
      UseQueryOptions<GetPlaceGeocodeQuery, GetPlaceGeocodeQueryVariables>
    >({
      enabled: false,
      fetchPolicy: 'network-only'
    });

    const {
      refetch,
      onResult
    }: UseQueryReturn<GetPlaceGeocodeQuery, GetPlaceGeocodeQueryVariables> =
      useGetPlaceGeocodeQuery(
        getPlaceGeocodeQueryVariables,
        getPlaceGeocodeQueryOptions
      );

    const isUpdateAllowed = computed<boolean>(() => {
      if (!user.value) {
        return false;
      }
      return (
        user.value?.role_type !== RoleType.VenueManager &&
        form.value.isUpdateAllowed
      );
    });

    const user = computed<any>(() => globalThis.$store.getters['$_app/user']);
    const organisation = computed(
      () => globalThis.$store.getters['$_vendor/organisation']
    );

    const { mutate } = updateProfile({ clientId: 'legacy' });
    const { mutate: orgMutate } = updateOrganisation({ clientId: 'legacy' });

    const switchToBooker = async () => {
      await mutate({ profile: { accountState: UserRoleState.Booker } });
      globalThis.$router.push(useGetLocalizedPath(SearchRoutes.SEARCH));
    };

    const onAddressInput = debounce(async function fn() {
      address.value = form.value.name;
      state.organisationNameInputCompleted = false;
    }, 500);

    const setCompaniesSuggestions = (res): void => {
      companiesSuggestions.value = res?.suggestions?.map((item, key) => ({
        ...item,
        id: key,
        label: item.legal_name + ' (' + item.coc_number + ')'
      }));
    };

    const onCoCInput = async function fn() {
      if (!form.value.coc) return;
      Vue.set(form.value._errors, 'coc', '');
      Vue.set(form.value._errors, 'vatNumber', '');

      try {
        const address = await searchAddressByCoC(form.value.coc);
        if (!address.address) {
          Vue.set(
            form.value._errors,
            'coc',
            root.$t('onboarding.organisation_details.errors.coc_not_found')
          );
          form.value.organisationAddress = '';
        } else {
          form.value.organisationAddress = address.address;
          form.value.financeAddress = address.address;
          form.value.vatNumber = address.org.btw;

          // enable useGetPlaceGeocodeQuery
          getPlaceGeocodeQueryOptions.enabled = true;
          getPlaceGeocodeQueryVariables.address = address.address;

          refetch();

          onResult((result: ApolloQueryResult<GetPlaceGeocodeQuery>) => {
            const placeId = result?.data?.get_geocode[0]?.place_id;
            form.value.placeId = placeId;
            form.value.financePlaceId = placeId;
          });
        }
      } catch (e) {
        Vue.set(
          form.value._errors,
          'coc',
          root.$t('onboarding.organisation_details.errors.coc_not_found')
        );
        form.value.organisationAddress = '';
      }
    };

    const addressAutocompleteSelected = id => {
      const company = companiesSuggestions.value.find(item => id === item.id);
      form.value.name = company.legal_name;
      form.value.coc = company.coc_number;
      companiesSuggestions.value = [];
      onCoCInput();
      state.organisationNameInputCompleted = true;
      Vue.set(form.value._errors, 'name', null);
    };

    const onRevert = (): void => {
      updateForm();
    };

    const organisationAddressChange = (): void => {
      form.value.financePlaceId = null;
    };

    const updatedOrgAddress = (val): void => {
      if (val.id) {
        form.value.financePlaceId = val.id;
      }
    };

    const setFinanceEmailByCurrentUser = (): void => {
      if (user.value && user.value.email) {
        if (form.value.financeEmail) {
          state.sameEmail = form.value.financeEmail === user.value.email;
        } else {
          form.value.financeEmail = user.value.email;
          state.sameEmail = true;
        }
      }
    };

    const onClose = (): void => {
      state.isInformingOrgUpdated = false;
    };

    const isChangesSaved = (): boolean => {
      return !isSettingsChanged() && state.isInformingOrgUpdated;
    };

    const isSettingsChanged = (): boolean => {
      if (isUpdateAllowed.value && organisation.value) {
        return JSON.stringify(form.value) !== JSON.stringify(formLoaded.value);
      }
      return false;
    };

    const updateForm = (): void => {
      form.value.loadFromModel(organisation.value);
      setFinanceEmailByCurrentUser();
      formLoaded.value = cloneDeep(form.value);
      if (form.value.organisationAddress) {
        if (!form.value.financeAddress) {
          form.value.financeAddress = form.value.organisationAddress;
          state.sameAddress = true;
        } else {
          state.sameAddress =
            form.value.financeAddress === form.value.organisationAddress;
        }
      }
    };

    const onSameEmailClick = (): void => {
      if (state.sameEmail) {
        form.value.financeEmail = user.value?.email;
      }
    };

    const createVenue = (): void => {
      globalThis.$router.push({ name: ROUTE_LIST_NAMES.ONBOARDING.VENUE.MAIN });
    };

    const closeResultPopup = (): void => {
      globalThis.$router.push({ name: ROUTE_LIST_NAMES.MAIN });
    };

    // Main submit function for organisation creation
    const nextPage = async () => {
      if (!form.value.validate(root)) return;
      state.isSaving = true;
      try {
        const organisationResponse = await globalThis.$store.dispatch(
          '$_vendor/saveOrganisation',
          form.value.buildSendData()
        );
        if (onProfilePage.value) {
          form.value.id = organisationResponse.organisation_id;
          form.value.organisationRating = 10;
          formLoaded.value = cloneDeep(form.value);
          state.isInformingOrgUpdated = true;
        } else {
          state.resultPopupVisible = true;
        }
        const organisationDetailsForm = new OrganisationDetailsForm();

        organisationDetailsForm.loadFromAPI(organisationResponse);
        globalThis.$store._mutations['$_vendor/SET_ORGANISATION'][0](
          organisationDetailsForm
        );
        globalThis.$store.dispatch('$_app/refetchUser');
      } catch (e: any) {
        if (e?.data?.entity === 'ValidOrganisation') {
          Vue.set(
            form.value._errors,
            'name',
            root.$t(`common.errors.${e.data.key}`)
          );
        }
        catchServerErr(e.data);
      }
      state.isSaving = false;
    };

    // Main submit function for organisation editing
    const onSaveChanges = () => {
      if (!form.value.id) {
        nextPage();
        return;
      }

      if (!state.organisationNameInputCompleted) {
        Vue.set(form.value._errors, 'name', '');
        form.value.name = '';
      }

      if (!form.value.validate()) {
        if (form.value._errors.financePlaceId) {
          Vue.set(
            form.value._errors,
            'financePlaceId',
            form.value._errors.financePlaceId
          );
          root.$scrollTo('#financePlaceId', 1500, { offset: -100 });
        }
        return;
      }

      state.isSaving = true;
      const requestFields = form.value.buildSendData();
      delete requestFields.organisation_type;
      delete requestFields.organisation_rating;
      requestFields.is_finance_coc_geo = true;
      delete requestFields.place_id;
      const input = toCamelCase(requestFields);
      orgMutate({ input }, {})
        .then(() => {
          formLoaded.value = cloneDeep(form.value);
          state.isInformingOrgUpdated = true;
        })
        .catch(({ graphQLErrors }) => {
          catchServerErr(graphQLErrors[0].extensions.responseBody);
          state.isInformingOrgUpdated = false;
        });
    };

    const catchServerErr = e => {
      if (!e || e.entity !== 'organisation') return;
      const error = Object.keys(e.meta).map(el => camelCase(el));
      vatErr.value = root.$t(`onboarding.organisation_details.errors.${e.key}`);
      root.$forceUpdate(); // TODO: check if needed
      root.$scrollTo(`#${error[0]}`, 500, {
        offset: -300
      });
    };

    const setupAddress = (val): void => {
      form.value._errors.financePlaceId = '';
      if (val.id) {
        form.value.financePlaceId = val.id;
        form.value.financeAddress = val.address;
      }
    };

    // Watchers
    watch(
      () => organisation.value,
      () => {
        updateForm();
      },
      { immediate: true }
    );

    watch(
      () => form.value.name,
      () => {
        if (form.value.name === '') companiesSuggestions.value = [];
      },
      { immediate: true }
    );

    watch(
      () => state.sameAddress,
      () => {
        if (state.sameAddress) {
          form.value.financeAddress = form.value.organisationAddress;
          form.value.financePlaceId = form.value.placeId;
        }
      },
      { immediate: true }
    );

    watch(
      () => form.value.vatNumber,
      () => {
        // Cleaning vat error on input change
        vatErr.value = '';
      },
      { immediate: true }
    );

    watch(
      () => user.value,
      () => {
        if (user.value?.email) {
          formLoaded.value.financeEmail = user.value.email;
          if (form.value.financeEmail) {
            state.sameEmail = form.value.financeEmail === user.value.email;
          } else {
            form.value.financeEmail = user.value.email;
            state.sameEmail = true;
          }
        }
      },
      { immediate: true }
    );

    const onOrganisationNameFocusOff = () => {
      if (!state.organisationNameInputCompleted) {
        Vue.set(
          form.value._errors,
          'name',
          root.$t('onboarding.organisation_details.errors.make_choice')
        );
      }
    };

    const onOrganisationNameFocusOn = () => {
      EventBus.$emit('refetchResults', form.value.name);
    };

    return {
      address,
      companiesSuggestions,
      form: computed(() => form.value),
      isContinueButtonDisabled,
      isUpdateAllowed,
      onAddressInput,
      onProfilePage,
      organisation,
      state,
      user,
      vatErr: computed(() => vatErr.value),
      vatRates,
      addressAutocompleteSelected,
      closeResultPopup,
      createVenue,
      isChangesSaved,
      isSettingsChanged,
      nextPage,
      onOrganisationNameFocusOff,
      onOrganisationNameFocusOn,
      onClose,
      onRevert,
      onSameEmailClick,
      onSaveChanges,
      organisationAddressChange,
      setCompaniesSuggestions,
      setupAddress,
      switchToBooker,
      updatedOrgAddress
    };
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.organisation-details {
  margin-bottom: 68px;
  &-rating {
    margin-bottom: 32px;
    .fa-circle-question {
      color: var.$blue-1;
      cursor: pointer;
    }
    &-title {
      margin-bottom: 20px;
      display: flex;
      align-items: center;
      justify-content: center;
      h1 {
        margin: 0 10px 0 0;
        text-align: center;
        word-break: break-word;
      }
      .wrapper {
        padding: 30px;
      }
      .popover-content {
        z-index: 10;
        width: 160px;
        background-color: var.$white;
        box-shadow: var.$shadow-dark-2;
        border-radius: 4px;
        padding: 14px;
        color: var.$dark-1;
      }
    }
    &-header {
      padding-top: 100px;
      &-label {
        text-align: center;
        margin-bottom: 24px;
        @include mixins.font-28px-38lh-Black;
      }
    }
  }

  .main-button {
    width: 100%;
  }

  &.full {
    width: 100%;
  }

  .form-checkbox ::v-deep {
    margin-bottom: 26px;
    .label {
      @include mixins.font-18px-24lh-Regular;
    }
  }
  .email-checkbox {
    margin-bottom: 42px;
  }
  .form-input {
    margin-bottom: 12px;
  }
}

.switcher {
  text-align: center;
  @include mixins.font-14px-20lh-Regular;
  margin-bottom: 20px;

  &--role {
    text-decoration: underline;

    &:hover {
      cursor: pointer;
    }
  }
}

.address-form {
  padding: 10px;
  .check-button {
    margin-top: 15px;
  }
}
</style>
