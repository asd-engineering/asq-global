<template>
  <section class="availability-save">
    <div class="availability-save-content">
      <p v-if="!spaceIds || !spaceIds.length">
        {{ $t('booking.availability.save.empty') }}
      </p>
      <p v-else-if="!value.slotTo || !value.slotFrom">
        {{ $t('booking.availability.save.no_date') }}
      </p>
      <template v-else>
        <div class="availability-save__range">{{ range }}</div>
        <div class="availability-save-actions">
          <div class="availability-save-actions-buttons">
            <WMButton
              data-gtm="availability_page_close_slots_button"
              color="danger"
              icon-class-name="fa-solid fa-lock fa-sm"
              @click="onClose"
            >
              <span style="margin-left: 5px">{{
                $t('booking.availability.save.actions.close')
              }}</span>
            </WMButton>
            <WMButton
              data-gtm="availability_page_open_slots_button"
              icon-class-name="fa-solid fa-lock-open fa-sm"
              @click="onUpdate({ opened: true })"
            >
              <span style="margin-left: 5px">{{
                $t('booking.availability.save.actions.open')
              }}</span>
            </WMButton>
          </div>
        </div>
        <WMModal
          v-model="confirmationModal.visible"
          @close="hasBookings = false"
        >
          <template v-if="hasBookings">
            <form
              class="slot-description-form"
              style="padding: 0 28px 20px 28px"
              @submit.prevent="
                onUpdate({
                  opened: !!confirmationModal.opened,
                  reason: $v.form.reason.$model,
                  form: $v.form
                });
                hasBookings = false;
              "
            >
              <h1>
                {{ $t('booking.availability.save.confirmation.heading') }}
              </h1>
              <p class="availability-save-confirmation__text">
                {{
                  $t('booking.availability.save.confirmation.hasBookings', {
                    date: range
                  })
                }}
              </p>
              <WMTextArea
                v-if="!confirmationModal.opened"
                v-model="$v.form.reason.$model"
                data-gtm="availability_slot_closing_reason_input"
                class="slot-description-form__textarea"
                :placeholder="
                  $t(
                    'booking.availability.form.slot_closing_reason_placeholder'
                  )
                "
              />
              <div class="availability-save-confirmation__actions">
                <WMButton
                  small
                  color="danger"
                  icon-class-name="fa-solid fa-check fa-xs"
                >
                  <span style="margin-left: 5px">
                    {{
                      $t(
                        'booking.availability.save.confirmation.actions.approve'
                      )
                    }}
                  </span>
                </WMButton>

                <WMButton
                  small
                  color="accent"
                  icon-class-name="fa-solid fa-arrow-left fa-xs"
                  @click="
                    confirmationModal.visible = false;
                    hasBookings = false;
                  "
                >
                  <span style="margin-left: 5px">
                    {{
                      $t('booking.availability.save.confirmation.actions.back')
                    }}
                  </span>
                </WMButton>
              </div>
            </form>
          </template>
          <template v-else>
            <form
              class="slot-description-form"
              style="padding: 0 28px 20px 28px"
              @submit.prevent="
                onUpdate({ reason: $v.form.reason.$model, form: $v.form })
              "
            >
              <h1>
                {{ $t('booking.availability.save.confirmation.heading') }}
              </h1>
              <p
                v-if="confirmationModal.opened"
                class="availability-save-confirmation__text"
              >
                {{
                  $t('booking.availability.save.confirmation.text', {
                    date: range
                  })
                }}
              </p>
              <p v-else class="availability-save-confirmation__text">
                {{
                  $t('booking.availability.save.confirmation.text-close', {
                    date: range
                  })
                }}
              </p>
              <WMTextArea
                v-if="!confirmationModal.opened"
                v-model="$v.form.reason.$model"
                data-gtm="availability_slot_closing_reason_input"
                class="slot-description-form__textarea"
                :placeholder="
                  $t(
                    'booking.availability.form.slot_closing_reason_placeholder'
                  )
                "
              />
              <div class="availability-save-confirmation__actions">
                <WMButton
                  small
                  color="danger"
                  icon-class-name="fa-solid fa-check fa-xs"
                >
                  <span style="margin-left: 5px">
                    {{
                      $t(
                        'booking.availability.save.confirmation.actions.approve'
                      )
                    }}
                  </span>
                </WMButton>
                <WMButton
                  small
                  color="accent"
                  icon-class-name="fa-solid fa-arrow-left fa-xs"
                  @click="confirmationModal.visible = false"
                >
                  <span style="margin-left: 5px">
                    {{
                      $t('booking.availability.save.confirmation.actions.back')
                    }}
                  </span>
                </WMButton>
              </div>
            </form>
          </template>
        </WMModal>
      </template>
    </div>
    <div
      v-if="spaces && spaces.length > 1 && value.slotFrom && value.slotTo"
      class="availability-save-notification"
    >
      <i18n
        path="booking.availability.save.actions.spaces"
        tag="span"
        class="availability-save-notification__label"
      >
        <template #icon>
          <i class="fa-solid fa-triangle-exclamation" />
        </template>
        <template #spaces>
          <Popover placement="bottom">
            <SpacePopover slot="content" :spaces="spaces" />
            <span class="availability-save-notification__counter">{{
              spaces.length
            }}</span>
          </Popover>
        </template>
      </i18n>
    </div>
  </section>
</template>

<script lang="ts">
import {
  defineComponent,
  computed,
  reactive,
  ref,
  SetupContext
} from '@vue/composition-api';
import {
  useUpdateSpacesAvailabilityMutation,
  Space,
  SpaceCalendarData,
  BookingStatus
} from '@/generated-types/graphql.types';
import { dateString, unixDate } from '@/util/dates';
import Popover from '@/components/Popover.vue';
import SpacePopover from '@/components/SpacePopover.vue';
import { unixTs, dateRange } from '@/util/dates';
import { ServerErrors } from '@/util/graphql';
import { validationMixin, Validation } from 'vuelidate';
import EventBus from '@/shared/services/eventBus';
import { Nullable } from '@/typings/global';
import { SlotsType } from '@/typings/general';
import { useToast } from 'vue-toastification/composition';

export default defineComponent({
  components: {
    Popover,
    SpacePopover
  },
  mixins: [validationMixin],
  validations: {
    form: {
      reason: {}
    }
  },
  props: {
    value: {
      type: Object as () => SlotsType,
      required: true
    },
    allVenueSpaces: {
      type: Array as () => Array<Space>,
      default: () => []
    },
    spaceIds: {
      type: Array as () => number[],
      default: () => []
    },
    spacesCalendarData: {
      type: Array as () => SpaceCalendarData[],
      default: () => []
    },
    isMonth: {
      type: Boolean,
      default: true
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const form = ref({
      reason: ''
    });
    const hasBookings = ref(false);
    const confirmationModal = reactive<{ visible: boolean; opened: boolean }>({
      visible: false,
      opened: false
    });

    const isSlotsDescriptionModalShown = ref<boolean>(false);

    const spaces = computed(() => {
      return props.allVenueSpaces
        ?.filter(space => props.spaceIds.includes(space.space_id))
        .map(space => ({
          name: space.space_name,
          image: space.space_images?.[0]?.image_url,
          description: space.internal_name
        }));
    });

    const { mutate } = useUpdateSpacesAvailabilityMutation({});

    const range = computed(() => {
      if (!props.value.slotFrom || !props.value.slotTo) return;

      const from = unixTs(props.value.slotFrom, globalThis.$timezone);
      const to = unixTs(props.value.slotTo, globalThis.$timezone);

      if (from.isSame(to, 'day')) {
        return `${from.format('ddd, D MMM h:mm a')} - ${to.format('h:mm a')}`;
      }
      return `${from.format('D MMMM')} - ${to.format('D MMMM')}`;
    });

    const spacesActiveBookings = computed(() => {
      return props.spacesCalendarData
        .filter(day => day?.space_bookings && day.space_bookings.length > 0)
        .map(day => day.space_bookings)
        .flat()
        .filter(
          booking =>
            booking?.booking_status &&
            [
              BookingStatus.Paid,
              BookingStatus.Pending,
              BookingStatus.PaymentProcessing
            ].includes(booking.booking_status)
        );
    });

    const onClose = () => {
      const hasBookingsAWithinClosingSlots = spacesActiveBookings.value.some(
        booking => {
          if (
            booking &&
            booking.slot_start &&
            booking.slot_end &&
            props.value.slotTo &&
            props.value.slotFrom
          ) {
            const bookingRange = dateRange(
              unixDate(booking?.slot_start),
              unixDate(booking.slot_end)
            );
            const availabilityRange = dateRange(
              props.value.slotFrom,
              props.value.slotTo
            );
            return availabilityRange.intersect(bookingRange);
          }
          return false;
        }
      );

      if (hasBookingsAWithinClosingSlots) {
        hasBookings.value = true;
      }
      onUpdate({ opened: false });
    };

    const toast = useToast();

    const onUpdate = async ({
      opened = confirmationModal.opened,
      reason = null,
      form = null
    }: {
      opened?: boolean;
      reason?: Nullable<string>;
      form?: Nullable<Validation>;
    }) => {
      if (!confirmationModal.visible) {
        return Object.assign(confirmationModal, {
          visible: true,
          opened
        });
      }
      confirmationModal.visible = false;

      if (form && form.$model.reason) {
        form.$reset();
      }

      if (!props.value.slotFrom || !props.value.slotTo) {
        return;
      }

      await mutate({
        input: {
          is_month: props.isMonth,
          spaces_ids: props.spaceIds,
          slot_from: dateString(props.value.slotFrom, globalThis.$timezone),
          slot_to: dateString(props.value.slotTo, globalThis.$timezone),
          is_opened: opened,
          reason
        }
      })
        .then(() => {
          if (opened) {
            toast.success(root.$tc('booking.availability.save.notifications.opened', props.spaceIds.length));
          } else {
            toast.error(root.$tc('booking.availability.save.notifications.closed', props.spaceIds.length));
          }
          EventBus.$emit('spacesAvailabilityUpdated', {});
        })
        .catch(({ graphQLErrors }) => {
          if (graphQLErrors) {
            const graphQLError = ServerErrors.extractGQLError(graphQLErrors);
            const errorKey = 'availability_management.non_working_day_selected';

            const toastText: string = graphQLError?.error?.key === errorKey
              ? root.$i18n.t(`common.errors.${errorKey}`)
              : root.$i18n.t(
                  'booking.availability.save.notifications.error'
                );
            toast.error(toastText);
          }
        });

      emit('input', {
        slotFrom: null,
        slotTo: null
      });
    };

    return {
      confirmationModal,
      form,
      hasBookings,
      isSlotsDescriptionModalShown,
      range,
      spaces,
      onClose,
      onUpdate
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.slot-description {
  &-form {
    text-align: center;
    word-break: break-word;

    &__textarea {
      margin-top: 10px;
    }
  }
}

.availability-save {
  box-sizing: border-box;
  width: 100%;
  height: 112px;
  padding: 0 17px;
  background-color: var.$white;

  @media #{var.$small} {
    padding: 12px 17px;
  }
  &-content {
    margin: 0 auto;
    max-width: 880px;
    display: flex;
    align-items: center;
    justify-content: space-around;
    @include mixins.font-20px-24lh-Bold;
    @media #{var.$small} {
      flex-direction: column;
      text-align: right;
    }
  }
  &-confirmation {
    &__text {
      @include mixins.font-18px-24lh-Regular;
      color: var.$dark-2;
      max-width: 360px;
      text-align: center;
    }
    &__actions {
      display: flex;
      align-items: center;
      justify-content: center;
      margin-top: 20px;
      & > * {
        margin: 0 10px;
      }
    }
  }
  &__range {
    @include mixins.font-18px-24lh-Medium;
    font-weight: 500;
    @media #{var.$small} {
      margin-bottom: 10px;
    }
  }
  p {
    @include mixins.font-18px-24lh-Medium;
    font-weight: 500;
    padding: 12px 0;
    @media #{var.$small} {
      position: static;
    }
  }
  &-actions {
    display: flex;
    align-items: center;
    @media #{var.$small} {
      flex-direction: column;
      align-items: center;
    }

    &-buttons {
      display: flex;

      button {
        padding: 0 30px;
      }
      @media #{var.$small} {
        margin-top: 10px;
      }

      & > * {
        margin-left: 12px;
      }
    }
  }
  &-notification {
    text-align: center;
    margin-top: 30px;
    height: 30px;
    line-height: 30px;
    @media #{var.$small} {
      margin-top: 8px;
    }

    &__label {
      position: relative;
      right: 30px;
      display: inline-flex;
      line-height: 24px;
      @media #{var.$small} {
        position: static;
      }
    }

    i {
      color: var.$yellow-1;
      margin-right: 10px;
      margin-top: 4px;
    }
    &__counter {
      cursor: pointer;
      box-sizing: border-box;
      display: inline-block;
      text-align: center;
      margin: 0 5px 0 5px;
      border-radius: 24px;
      border: var.$border-1-dark-4;
      @include mixins.font-12px-16lh-Regular;
      height: 24px;
      line-height: 23px;
      min-width: 24px;
      background-color: var.$white;
    }
  }
}
</style>
