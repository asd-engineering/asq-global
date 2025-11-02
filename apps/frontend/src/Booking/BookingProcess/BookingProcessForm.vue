<template>
  <form
    v-if="$v.formData"
    class="manual-booking-form"
    @submit.prevent="handleSubmit($v.formData)"
  >
    <section class="manual-booking-form-meeting">
      <p>{{ $t('booking.manual.request.form.meeting.title') }}</p>
      <WMInput
        v-if="$v.formData.meeting"
        v-model="$v.formData.meeting.$model"
        data-gtm="booking_checkout_meeting_name_input"
        class="manual-booking-form__field"
        required
        :label="$t('booking.manual.request.form.meeting.name.label')"
        :placeholder="
          $t('booking.manual.request.form.meeting.name.placeholder')
        "
      />
      <WMInput
        v-if="$v.formData.description"
        v-model="$v.formData.description.$model"
        data-gtm="booking_checkout_meeting_description_input"
        class="manual-booking-form__field"
        :label="
          $t(
            `booking.manual.request.form.meeting.description.${
              booking && booking.is_discount_applied
                ? 'discount_label'
                : 'label'
            }`
          )
        "
        :placeholder="
          $t(
            `booking.manual.request.form.meeting.description.${
              booking && booking.is_discount_applied
                ? 'discount_placeholder'
                : 'placeholder'
            }`
          )
        "
        :required="
          booking && booking.is_discount_applied && !booking.booking_meta.coupon
        "
      />
      <template v-if="paymentOptionsStatus">
        <p>{{ $t('booking.manual.request.form.payment_options.label') }}</p>
        <div
          class="payment-method-selector"
          data-gtm="booking_checkout_payment_method_selector"
        >
          <WMRadio
            v-for="option in paymentOptions"
            :key="option.index"
            :id="option.key"
            class="radio"
            :checked="!!option.index === formData.isAfterpayRequested"
            :value="option.label"
            @input="handlePaymentSelectionInput(option)"
            >{{ option.label }}
          </WMRadio>
        </div>
      </template>
    </section>

    <section class="manual-booking-form-user">
      <p>{{ $t('booking.manual.request.form.user.title') }}</p>
      <ul class="manual-booking-form-user__list">
        <ListItem v-if="user">
          <template #main-content>
            {{ `${user.first_name} ${user.last_name}` }}
          </template>
        </ListItem>
        <ListItem v-if="user && user.phone">
          <template #main-content>
            {{ user.phone }}
          </template>
        </ListItem>
        <ListItem v-if="user && user.email">
          <template #main-content>
            {{ user.email }}
          </template>
        </ListItem>
      </ul>
      <section class="manual-booking-form-user-organization">
        <div class="manual-booking-form-user-organization-label">
          <p>{{ $t('booking.manual.request.form.user.organization.title') }}</p>
          <Popover :offset="[0, -132]">
            <div class="popover-icon">
              <i class="fa-solid fa-circle-question fa-sm" />
            </div>
            <div slot="content" class="popover-content">
              {{
                $t('booking.manual.request.form.user.organization.popover_text')
              }}
            </div>
          </Popover>
        </div>
        <WMInput
          v-if="$v.formData.organization.organisation_name"
          v-model="$v.formData.organization.organisation_name.$model"
          data-gtm="booking_checkout_organization_name_input"
          class="manual-booking-form__field"
          :max-length="50"
          :label="
            $t(
              'booking.manual.request.form.user.organization.name.label'
            )
          "
        />
        <WMInput
          v-if="$v.formData.organization.billing_address"
          v-model="$v.formData.organization.billing_address.$model"
          data-gtm="booking_checkout_organization_billing_address_input"
          class="manual-booking-form__field"
          :max-length="100"
          :label="
            $t(
              'booking.manual.request.form.user.organization.address.label'
            )
          "
        />
        <WMInput
          v-if="$v.formData.organization.kvk_number"
          v-model="$v.formData.organization.kvk_number.$model"
          data-gtm="booking_checkout_organization_kvk_number_input"
          class="manual-booking-form__field"
          :error="
            $v.formData.organization.kvk_number.$invalid &&
            $v.formData.organization.kvk_number.$model &&
            $t('onboarding.organisation_details.errors.coc_wrong_length')
          "
          :label="
            $t(
              'booking.manual.request.form.user.organization.kvk.label'
            )
          "
          :max-length="8"
          :input-type="'number'"
          @input="
            event =>
              ($v.formData.organization.kvk_number.$model = event.toString())
          "
        />
        <WMTextArea
          v-if="$v.formData.organization.afterpay_description"
          v-model="$v.formData.organization.afterpay_description.$model"
          data-gtm="booking_checkout_organization_kvk_description_textarea"
          class="manual-booking-form__field"
          :max-length="1000"
          :error="afterpayDescriptionValidationError"
          :label="
            $t(
              'booking.manual.request.form.user.organization.kvk.description'
            )
          "
          :is-light-style="true"
        />
      </section>

      <WMCheckbox
        v-if="$v.formData.terms"
        v-model="$v.formData.terms.$model"
        data-gtm="booking_checkout_terms_agreement_checkbox"
        required
        class="manual-booking-form-user__checkbox"
        size="small"
        :style="{ marginTop: '20px' }"
        :inline="false"
      >
        <span class="manual-booking-form-user__checkbox-label">
          {{ $t('booking.manual.request.form.user.terms.label') }}
          <router-link
            :to="
              useGetLocalizedPath(
                `${HelpdeskRoutes.Main}/general-conditions/terms-of-use`
              )
            "
            class="link-dark"
            target="_blank"
          >
            {{ $t('booking.manual.request.form.user.terms.link') }}
          </router-link>
        </span>
        <span
          v-if="booking && booking.space.venue.venue_rules"
          class="manual-booking-form-user__checkbox-label"
        >
          {{ $t('signup_email.label_and') }}
          <a
            :href="
              useGetLocalizedPath(
                `customer/venue${booking.space.venue.venue_url}`
              )
            "
            target="_blank"
            class="link-dark"
            >{{ $t('booking.manual.request.form.user.terms.location_rules') }}
          </a>
        </span>
      </WMCheckbox>
    </section>

    <WMButton
      data-gtm="booking_checkout_continue_button"
      straight
      :disabled="$v.formData.$invalid"
      type="submit"
      class="submit-button"
      :icon-class-name="`${
        $v.formData.$invalid ? '' : 'fa-solid fa-arrow-right fa-lg'
      }`"
    >
      <span style="margin-left: 5px">{{
        $v.formData.$invalid
          ? $t('booking.manual.request.form.actions.submit.invalid')
          : $t('booking.manual.request.form.actions.submit.valid')
      }}</span>
    </WMButton>
  </form>
</template>

<script lang="ts">
import {
  maxLength,
  minLength,
  required,
  requiredIf
} from 'vuelidate/lib/validators';
import { Validation, validationMixin } from 'vuelidate';
import { Booking, BookingStatus } from '@/generated-types/graphql.types';
import Maybe from 'graphql/tsutils/Maybe';
import {
  computed,
  defineComponent,
  reactive,
  SetupContext,
  watch
} from '@vue/composition-api';
import { cleanObjectForGTM } from '@/util/gtm/gtmFunctions';
import { dateString } from '@/util/dates';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import ListItem from '@/uikit/ListItem.vue';
import Popover from '@/components/Popover.vue';
import { HelpdeskRoutes } from '@/Helpdesk/helpdesk.const';

export default defineComponent({
  components: {
    ListItem,
    Popover
  },
  mixins: [validationMixin],
  validations: {
    formData: {
      meeting: {
        required
      },
      description: {
        required: requiredIf(function () {
          return (
            this.booking &&
            this.booking.is_discount_applied &&
            !this.booking.booking_meta.coupon
          );
        }),
        maxLength: maxLength(255)
      },
      isAfterpayRequested: {
        required
      },
      organization: {
        organisation_name: {
          maxLength: maxLength(50)
        },
        billing_address: {
          maxLength: maxLength(100)
        },
        kvk_number: {
          maxLength: maxLength(8),
          minLength: minLength(8)
        },
        afterpay_description: {
          maxLength: maxLength(1000)
        }
      },
      terms: {
        checked: value => value === true
      }
    }
  },
  props: {
    booking: {
      type: Object as () => Maybe<Booking>,
      default: null
    },
    user: {
      type: Object as any,
      default: null
    },
    afterpayDescriptionValidationError: {
      type: String,
      default: ''
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const paymentOptions = computed<
      { label: string; index: number; key: string }[]
    >(() => {
      let defaultPaymentOptions = [
        {
          label: root
            .$t('booking.manual.request.form.payment_options.direct_payment')
            .toString(),
          index: 0,
          key: 'direct'
        }
      ];

      const afterpayOption = {
        label: root
          .$t('booking.manual.request.form.payment_options.post_payment')
          .toString(),
        index: 1,
        key: 'afterpay'
      };

      if (props.booking?.space?.is_afterpay_allowed) {
        if (props.booking?.space?.is_payment_options_selectable) {
          // If afterpay is allowed and payment options are selectable, add afterpay option
          defaultPaymentOptions.push(afterpayOption);
        } else {
          // If afterpay is allowed but payment options are not selectable, set afterpay as default
          defaultPaymentOptions = [afterpayOption];
        }
      }
      return defaultPaymentOptions;
    });

    /**
     * Handle payment selection input. Form data isAfterpayRequested is set to true only
     * if option with index 1 is selected
     * @param option
     */
    const handlePaymentSelectionInput = (option: {
      label: string;
      index: number;
      key: string;
    }): void => {
      formData.isAfterpayRequested = !!option.index;
    };

    const paymentOptionsStatus = computed(() => {
      return !(
        props.booking?.origin &&
        props.booking.origin?.booking_status === BookingStatus.Paid
      );
    });

    const formData = reactive({
      meeting: props.booking?.meeting_name,
      description: props.booking?.meeting_description,
      isAfterpayRequested: undefined,
      terms: false,
      organization: {
        organisation_name: '',
        billing_address: '',
        kvk_number: '',
        afterpay_description: ''
      }
    });

    watch(
      () => props.booking,
      () => {
        const hasMoreThanOnePaymentMethod =
          props.booking?.space?.is_afterpay_allowed &&
          props.booking?.space?.is_payment_options_selectable;
        if (props.booking && !hasMoreThanOnePaymentMethod) {
          formData.isAfterpayRequested =
            !!props.booking?.space?.is_afterpay_allowed;
        }
      },
      { immediate: true }
    );

    watch(
      () => props.booking?.origin,
      booking => {
        if (booking) {
          formData.meeting = booking.meeting_name;
          formData.description = booking.meeting_description;
          formData.isAfterpayRequested = booking.is_afterpay_requested;
          if (booking.order.order_meta.organisation_name) {
            formData.organization.organisation_name =
              booking.order.order_meta.organisation_name;
            formData.organization.billing_address =
              booking.order.order_meta.billing_address;
            formData.organization.kvk_number =
              booking.order.order_meta.kvk_number;
            formData.organization.afterpay_description =
              booking.order.order_meta.afterpay_description || '';
          }
        }
      },
      { immediate: true }
    );

    const handleSubmit = (form: Validation): void => {
      if (props.booking) {
        let analyticsData = cleanObjectForGTM(props.booking);
        analyticsData.booking_start = dateString(analyticsData.slot_start);
        analyticsData.booking_end = dateString(analyticsData.slot_start);
        analyticsData.is_afterpay_requested = form.$model.isAfterpayRequested;
        analyticsData.afterpay_description =
          form.$model.organization.afterpay_description.$model;

        if (analyticsData.booking_type === 'DIRECT') {
          // Send event
          globalThis.$gtm.trackEvent({
            event: 'direct_booking_summary',
            category: 'bookings',
            action: 'direct_booking_summary',
            label: undefined,
            value: props.booking?.booking_id,
            noninteraction: false
          });
        } else {
          // Send event
          globalThis.$gtm.trackEvent({
            event: 'booking_request_summary',
            category: 'bookings',
            action: 'booking_request_summary',
            label: undefined,
            value: props.booking?.booking_id,
            noninteraction: false
          });
        }

        emit('submit', form.$model);
      }
    };

    return {
      formData,
      paymentOptions,
      paymentOptionsStatus,
      HelpdeskRoutes,
      handlePaymentSelectionInput,
      handleSubmit,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.ui-textarea__label {
  color: var.$dark-2 !important;
  font-weight: normal !important;
  font-size: 14px !important;
  line-height: 20px !important;
}

.manual-booking {
  &-form {
    .submit-button {
      margin-bottom: 20px;
    }

    .form-label {
      margin-top: 20px;
    }

    &-meeting {
      margin-top: 24px;
    }
    &-user {
      margin: 20px 0;

      li.we-list__item {
        margin: 0;
        padding: 10px 0;
        @include mixins.font-16px-22lh-Regular;
      }

      &-organization {
        margin-top: 12px;
        text-align: justify;

        &-label {
          display: flex;
          align-items: center;

          .popover-icon {
            margin-left: 10px;
            color: var.$blue-1;
            cursor: pointer;
          }
        }
      }

      #{&}__checkbox {
        padding: 0;
      }
      #{&}__checkbox-label {
        @include mixins.font-14px-20lh-Regular;
        a {
          font-weight: 500;
          text-decoration: underline;
        }
      }
    }
    &__field {
      padding-bottom: 12px;
    }
    p {
      color: var.$blue-2;
      margin: 14px 0;
      font-size: 16px;
    }

    .payment-method-selector {
      margin: 14px 0;

      .radio {
        margin-top: 5px;
        display: flex;
        ::v-deep {
          input {
            appearance: auto;
            -moz-appearance: auto;
            -webkit-appearance: auto;
            margin: 2px 10px 5px 2px;
          }
          label {
            font-size: 18px;
            text-align: left;
          }
        }
      }
    }
  }
}
</style>
