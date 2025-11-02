<template>
  <section v-if="booking" class="payment-details">
    <h1>{{ $t('booking.payment_screen.booking_details') }}</h1>
    <section
      v-if="booking.order && booking.order.booker"
      class="payment-details-booker"
    >
      <p>{{ $t('booking.payment_screen.booker_details') }}</p>
      <ul class="payment-details-booker__list">
        <ListItem>
          <template #main-content>
            {{
              booking.order.booker.first_name.concat(
                ' ',
                booking.order.booker.last_name
              )
            }}
          </template>
        </ListItem>
        <ListItem v-if="booking.order.booker.phone">
          <template #main-content>
            {{ booking.order.booker.phone }}
          </template>
        </ListItem>
        <ListItem v-if="booking.order.booker.email">
          <template #main-content>
            {{ booking.order.booker.email }}
          </template>
        </ListItem>
        <ListItem
          v-if="
            booking.order.order_meta &&
            booking.order.order_meta.organisation_name
          "
        >
          <template #main-content>
            {{ booking.order.order_meta.organisation_name }}
          </template>
        </ListItem>
        <ListItem
          v-if="
            booking.order.order_meta && booking.order.order_meta.billing_address
          "
        >
          <template #main-content>
            {{ booking.order.order_meta.billing_address }}
          </template>
        </ListItem>
      </ul>
    </section>
    <section v-if="timeline && timeline.PAY" class="payment-details-payer">
      <form
        class="payment-details-payer__form"
        @submit.prevent="submitPayer($v.payer, formPhoneNumber)"
      >
        <div class="payment-details-payer-heading">
          <p>
            {{ $t('booking.payment_screen.payer_details.payer_information') }}
          </p>
          <WMCheckbox
            v-model="$v.payer.isOrganisation.$model"
            size="small"
            :inline="false"
            :label="
              $t(
                'booking.manual.request.form.user.organization.label'
              )
            "
          />
        </div>
        <div class="payment-details-payer-content">
          <WMInput
            v-model="$v.payer.full_name.$model"
            :error="errors.fields.full_name"
            class="payment-details-payer__field"
            required
            :label="
              $t(
                'booking.payment_screen.payer_details.full_name_label'
              )
            "
            :placeholder="
              $t(
                'booking.payment_screen.payer_details.full_name_placeholder'
              )
            "
          />
          <PhoneNumber
            v-model="formPhoneNumber"
            :error="errors.fields.phone_number"
            :validate="isPhoneShouldValidating"
            :label="
              $t(
                'booking.payment_screen.payer_details.phone_number_label'
              )
            "
            :placeholder="
              $t(
                'booking.payment_screen.payer_details.phone_number_label'
              )
            "
            class="payment-details-payer__field"
            required
            :autofocused="false"
            @validated="
              valid => phoneValidated(valid, formPhoneNumber, $v.payer)
            "
          />
          <WMInput
            v-model="$v.payer.email.$model"
            :error="errors.fields.email"
            class="payment-details-payer__field"
            required
            :label="
              $t(
                'booking.payment_screen.payer_details.email_address_label'
              )
            "
            placeholder="john@doe.com"
          />
          <section
            v-if="$v.payer.isOrganisation.$model"
            class="payment-details-payer-organisation"
          >
            <WMInput
              v-model="$v.payer.organisation.$model"
              :error="errors.fields.organisation"
              class="payment-details-payer__field"
              required
              :label="
                $t(
                  'booking.payment_screen.payer_details.organisation_name_label'
                )
              "
              placeholder="The Gradient B.V."
            />
            <WMInput
              v-model="$v.payer.address.$model"
              :error="errors.fields.address"
              class="payment-details-payer__field"
              required
              :label="
                $t(
                  'booking.payment_screen.payer_details.organisation_address_label'
                )
              "
              :placeholder="
                $t(
                  'booking.payment_screen.payer_details.organisation_address_placeholder'
                )
              "
            />
          </section>
          <Tip v-if="errors.general" type="error">
            {{ errors.general }}
          </Tip>
        </div>
        <div class="payment-details-payer-footer">
          <WMCheckbox
            v-model="$v.payer.terms.$model"
            required
            :error="errors.fields.terms"
            class="payment-details-payer__checkbox"
            size="small"
            inline
          >
            <span class="payment-details-payer__checkbox-label">
              {{ $t('booking.manual.request.form.user.terms.label') }}
              <router-link
                :to="useGetLocalizedPath(`${HelpdeskRoutes.Main}/general-conditions/terms-of-use`)"
                class="link-dark"
                target="_blank"
              >
                {{ $t('booking.manual.request.form.user.terms.link') }}
              </router-link>
            </span>
          </WMCheckbox>
        </div>
        <WMButton
          straight
          :disabled="$v.$invalid"
          :icon-class-name="`${
            $v.$invalid ? '' : 'fa-solid fa-arrow-right fa-lg'
          }`"
        >
          <span style="margin-left: 5px">
            {{
              $v.$invalid
                ? $t('booking.manual.request.form.actions.submit.invalid')
                : $t('booking.manual.request.form.actions.submit.valid')
            }}
          </span>
        </WMButton>
      </form>
    </section>
  </section>
</template>

<script lang="ts">
import {computed, defineComponent, onUnmounted, ref} from '@vue/composition-api';
import {
  Booking,
  GetBookingByHashDocument,
  InputMaybe,
  PayerInput,
  useAddBookingPayerMutation,
  PhoneNumber as PhoneNumberType
} from '@/generated-types/graphql.types';
import PhoneNumber from '@/uikit/PhoneNumber/PhoneNumber.vue';
import Tip from '@/uikit/Tip.vue';
import { Validation, validationMixin } from 'vuelidate';
import { required, email, requiredIf } from 'vuelidate/lib/validators';
import { serverValidationMixin, useValidation } from '@/util/validation';
import { BookingRoutes } from '@/Booking/booking.const';
import { HelpdeskRoutes } from '@/Helpdesk/helpdesk.const';
import { getBookingTimeline } from '@/Booking/utils/bookings';
import { getOperationName } from 'apollo-link';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import ListItem from '@/uikit/ListItem.vue';
import useStructuredData, {UseStructuredDataReturn} from "@/shared/composables/useStructuredData";
import EventBus from "@/shared/services/eventBus";

export default defineComponent({
  components: {
    ListItem,
    PhoneNumber,
    Tip
  },
  mixins: [validationMixin, serverValidationMixin],
  validations: {
    payer: {
      full_name: {
        required
      },
      email: {
        required,
        email
      },
      isOrganisation: {},
      organisation: {
        requiredIf: requiredIf(function (this: any) {
          return this.payer.isOrganisation;
        })
      },
      address: {
        requiredIf: requiredIf(function (this: any) {
          return this.payer.isOrganisation;
        })
      },
      terms: {
        checked: value => value === true
      }
    }
  },
  props: {
    booking: {
      type: Object as () => Booking,
      default: null
    }
  },
  setup(props) {
    const payer = ref({
      full_name: '',
      email: '',
      address: '',
      organisation: '',
      isOrganisation: false,
      terms: false
    });
    const { errors, validate, serverErrors } = useValidation();
    const { mutate } = useAddBookingPayerMutation({});
    const timeline = computed(() => getBookingTimeline(props.booking, false));
    const isPhoneShouldValidating = ref<boolean>(false);
    const isPhoneValid = ref<boolean>(false);
    const formPhoneNumber = ref('');

    const phoneValidated = (
      val: boolean,
      phone: InputMaybe<PhoneNumberType>,
      form: Validation
    ): void => {
      isPhoneShouldValidating.value = false;
      isPhoneValid.value = val;
      if (val) submitPayer(form, phone);
    };

    const {
      injectStructuredData,
      ejectStructuredData
    }: UseStructuredDataReturn = useStructuredData();

    EventBus.$on('onBreadcrumbsReady', data => {
      injectStructuredData({
        '@context': 'https://schema.org',
        ...data
      });
    });

    onUnmounted(() => {
      ejectStructuredData();
    });

    const submitPayer = async (
      form: Validation,
      phone: InputMaybe<PhoneNumberType>
    ) => {
      isPhoneShouldValidating.value = true;
      try {
        const valid = validate(form);
        if (!valid || !isPhoneValid.value) {
          return;
        }
        const { full_name, email, organisation, address } = form.$model;

        const input: PayerInput = {
          full_name,
          email,
          organisation: organisation || undefined,
          address: address || undefined,
          phone_number: phone,
          booking_id: props.booking.booking_id
        };
        await mutate(
          { input },
          {
            awaitRefetchQueries: true,
            refetchQueries: [getOperationName(GetBookingByHashDocument)!]
          }
        ).then(() => {
          globalThis.$router.push(
            useGetLocalizedPath(
              `${BookingRoutes.BOOKING}${BookingRoutes.PAYMENT}/${props.booking.booking_hash}/${BookingRoutes.PAY}`
            )
          );
        });
      } catch (errors: any) {
        validate(form, errors);
      }
    };

    return {
      errors,
      formPhoneNumber,
      isPhoneShouldValidating,
      payer,
      serverErrors,
      timeline,
      HelpdeskRoutes,
      phoneValidated,
      submitPayer,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.payment-details {
  &-payer {
    &-heading {
      display: flex;
      align-items: center;
      justify-content: space-between;
      margin-top: 12px;
      p {
        @include mixins.font-16px-22lh-Regular;
      }
    }
    &__checkbox {
      padding-top: 12px;
      margin-bottom: 10px;

      a {
        text-decoration: underline;
        color: var.$dark-1;
        font-weight: bold;
      }
      &::v-deep &-label {
        @include mixins.font-16px-22lh-Regular;
      }
    }
    &__field {
      margin-bottom: 12px;
    }
  }
  &-booker {
    margin-top: 20px;
    p {
      @include mixins.font-16px-22lh-Regular;
    }
    &__list {
      margin-top: 12px;
      label {
        @include mixins.font-12px-16lh-Regular;
        color: var.$dark-3;
        display: block;
        margin-bottom: 8px;
      }
    }
  }
}
</style>
