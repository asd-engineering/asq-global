<template>
  <section class="notifications">
    <h1 class="notifications__title">
      {{ $t('notifications.manage_notifications.title') }}
    </h1>
    <p class="notifications__description">
      {{ $t('notifications.manage_notifications.description') }}
    </p>
    <h2 class="notifications__subtitle">
      {{ $t('notifications.manage_notifications.subtitle') }}
    </h2>
    <ul class="notifications__steps">
      <li class="notifications__steps__view">
        {{ $t('notifications.manage_notifications.steps.view') }}
      </li>
      <li class="notifications__steps__toggle">
        {{ $t('notifications.manage_notifications.steps.toggle') }}
      </li>
      <li class="notifications__steps__save">
        {{ $t('notifications.manage_notifications.steps.save') }}
      </li>
    </ul>
    <div class="notifications__legend">
      <span>
        <i class="fa-solid fa-envelope fa-lg"></i>
        <span>{{ $t('common.email') }}</span>
      </span>
      <span>
        <i class="fa-solid fa-comment-sms fa-lg"></i>
        <span>{{ $t('common.sms') }}</span>
      </span>
      <span>
        <i class="fa-solid fa-message fa-lg"></i>
        <span>{{
          $t('notifications.manage_notifications.internal_message')
        }}</span>
      </span>
    </div>
    <form class="notifications__form" @submit.prevent>
      <div class="notifications__form__events-list">
        <InputHeader
          v-if="adminNotifications.length > 0"
          :title="
            $t(
              `notifications.manage_notifications.event_scopes.${EventScope.Admin}`
            )
          "
        />
        <FormCheckbox
          v-for="event in adminNotifications"
          :key="event.event_id"
          v-model="form.events[event.event_id]"
          :icon-classes="[
            event.email ? 'fa-solid fa-envelope fa-lg' : '',
            event.sms ? 'fa-solid fa-comment-sms fa-lg' : '',
            event.event_type !== EventNotificationType.System
              ? 'fa-solid fa-message fa-lg'
              : ''
          ]"
          :disabled="!event.is_editable"
          :inline="true"
          :label="
            $t(
              `notifications.manage_notifications.events_description.${event.event_name}`
            )
          "
          @click="isFormChanged = true"
        />
        <InputHeader
          v-if="authNotifications.length > 0"
          :title="
            $t(
              `notifications.manage_notifications.event_scopes.${EventScope.Authentication}`
            )
          "
        />
        <FormCheckbox
          v-for="event in authNotifications"
          :key="event.event_id"
          v-model="form.events[event.event_id]"
          :disabled="!event.is_editable"
          :icon-classes="[
            event.email ? 'fa-solid fa-envelope fa-lg' : '',
            event.sms ? 'fa-solid fa-comment-sms fa-lg' : '',
            event.event_type !== EventNotificationType.System
              ? 'fa-solid fa-message fa-lg'
              : ''
          ]"
          :inline="true"
          :label="
            $t(
              `notifications.manage_notifications.events_description.${event.event_name}`
            )
          "
          @click="isFormChanged = true"
        />
        <InputHeader
          v-if="bookingNotifications.length > 0"
          :title="
            $t(
              `notifications.manage_notifications.event_scopes.${EventScope.Booking}`
            )
          "
        />
        <FormCheckbox
          v-for="event in bookingNotifications"
          :key="event.event_id"
          v-model="form.events[event.event_id]"
          :disabled="!event.is_editable"
          :icon-classes="[
            event.email ? 'fa-solid fa-envelope fa-lg' : '',
            event.sms ? 'fa-solid fa-comment-sms fa-lg' : '',
            event.event_type !== EventNotificationType.System
              ? 'fa-solid fa-message fa-lg'
              : ''
          ]"
          :inline="true"
          :label="
            $t(
              `notifications.manage_notifications.events_description.${event.event_name}`
            )
          "
          @click="isFormChanged = true"
        />
        <InputHeader
          v-if="locationNotifications.length > 0"
          :title="
            $t(
              `notifications.manage_notifications.event_scopes.${EventScope.Location}`
            )
          "
        />
        <FormCheckbox
          v-for="event in locationNotifications"
          :key="event.event_id"
          v-model="form.events[event.event_id]"
          :disabled="!event.is_editable"
          :icon-classes="[
            event.email ? 'fa-solid fa-envelope fa-lg' : '',
            event.sms ? 'fa-solid fa-comment-sms fa-lg' : '',
            event.event_type !== EventNotificationType.System
              ? 'fa-solid fa-message fa-lg'
              : ''
          ]"
          :inline="true"
          :label="
            $t(
              `notifications.manage_notifications.events_description.${event.event_name}`
            )
          "
          @click="isFormChanged = true"
        />
      </div>
    </form>
    <p class="notifications__footer">
      {{ $t('notifications.manage_notifications.footer') }}
    </p>
    <SaveFooter
      :on-revert="onRevertChanges"
      :on-save="onSaveChanges"
      :on-close="onClose"
      :is-changed="hasChanges"
      :is-saved="isChangesSaved"
    />
  </section>
</template>

<script lang="ts">
import InputHeader from '@/components/InputHeader.vue';
import FormCheckbox from '@/shared/components/form/FormCheckbox.vue';
import SaveFooter from '@/pages/profile/components/SaveFooter.vue';
import {
  computed,
  defineComponent,
  ref,
  watch,
  SetupContext
} from '@vue/composition-api';
import {
  GetSystemNotificationsQuery,
  GetSystemNotificationsQueryVariables,
  useGetSystemNotificationsQuery,
  Event,
  EventNotificationType,
  EventScope,
  UserRoleState,
  GetUserNotificationsQuery,
  GetUserNotificationsQueryVariables,
  useGetUserNotificationsQuery,
  AccountEvent,
  UpdateUserNotificationsPreferencesMutation,
  UpdateUserNotificationsPreferencesMutationVariables,
  useUpdateUserNotificationsPreferencesMutation
} from '@/generated-types/graphql.types';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import { UseMutationReturn } from '@vue/apollo-composable/dist/useMutation';
import { cloneDeep, isEqual } from 'lodash';
import { useToast } from 'vue-toastification/composition';

type UserEvent = Pick<AccountEvent, 'event_id' | 'is_enabled'>;

export default defineComponent({
  components: {
    InputHeader,
    FormCheckbox,
    SaveFooter
  },
  setup(_: any, context: SetupContext) {
    const { root } = context;
    const user = computed<any>(() => globalThis.$store.getters['$_app/user']);
    const form = ref({
      events: {}
    });
    const notificationsBackup = ref({
      events: {}
    });
    const isFormUpdated = ref<boolean>(false);

    const {
      result: allSystemNotifications
    }: UseQueryReturn<
      GetSystemNotificationsQuery,
      GetSystemNotificationsQueryVariables
    > = useGetSystemNotificationsQuery({ fetchPolicy: 'cache-and-network' });
    const availableNotifications = computed<Event[]>(() => {
      return (
        (user.value &&
          allSystemNotifications?.value?.get_system_notifications.filter(
            (notification: Event) => {
              return user.value.account_state === UserRoleState.Booker
                ? notification.is_booker
                : notification.is_vendor;
            }
          )) ||
        ([] as Event[])
      );
    });

    const adminNotifications = computed<Event[]>(
      () =>
        availableNotifications.value?.filter(
          (notification: Event) => notification.event_scope === EventScope.Admin
        ) || ([] as Event[])
    );
    const authNotifications = computed(
      () =>
        availableNotifications.value?.filter(
          (notification: Event) =>
            notification.event_scope === EventScope.Authentication
        ) || ([] as Event[])
    );
    const bookingNotifications = computed(
      () =>
        availableNotifications.value?.filter(
          (notification: Event) =>
            notification.event_scope === EventScope.Booking
        ) || ([] as Event[])
    );
    const locationNotifications = computed(
      () =>
        availableNotifications.value?.filter(
          (notification: Event) =>
            notification.event_scope === EventScope.Location
        ) || ([] as Event[])
    );

    watch(
      () => availableNotifications.value,
      () => {
        const events =
          availableNotifications.value?.map((notification: Event) => {
            return {
              event_id: notification.event_id,
              is_enabled: true
            };
          }) || [];
        form.value = {
          events: events.reduce((acc: any, notification: UserEvent) => {
            acc[notification.event_id] = notification.is_enabled;
            return acc;
          }, {})
        };
      },
      { immediate: true }
    );

    const {
      result: allUserNotifications,
      refetch: refetchUserNotifications
    }: UseQueryReturn<
      GetUserNotificationsQuery,
      GetUserNotificationsQueryVariables
    > = useGetUserNotificationsQuery({ fetchPolicy: 'no-cache' });

    const userNotifications = computed<number[]>(() => {
      return allUserNotifications.value?.get_all_user_system_notifications.map(
        (notification: UserEvent) => {
          return {
            event_id: notification.event_id,
            is_enabled: notification.is_enabled
          };
        }
      );
    });

    const setUserNotificationsToForm = (): void => {
      userNotifications.value?.forEach((notification: UserEvent) => {
        if (form.value.events[notification.event_id] !== undefined) {
          form.value.events[notification.event_id] = notification.is_enabled;
        }
      });
      notificationsBackup.value.events = cloneDeep(form.value.events);
    };

    watch(
      () => [userNotifications.value, form.value.events],
      () => {
        if (userNotifications.value && Object.keys(form.value.events).length) {
          setUserNotificationsToForm();
        }
      },
      { immediate: true }
    );

    const hasChanges = (): boolean => {
      isFormUpdated.value = false;
      return !isEqual(form.value, notificationsBackup.value);
    };

    const onRevertChanges = (): void => {
      setUserNotificationsToForm();
    };

    const {
      mutate
    }: UseMutationReturn<
      UpdateUserNotificationsPreferencesMutation,
      UpdateUserNotificationsPreferencesMutationVariables
    > = useUpdateUserNotificationsPreferencesMutation();

    const toast = useToast();
    const onSaveChanges = (): void => {
      const input = Object.keys(form.value.events).map((key: string) => {
        const _key = Number(key);
        return {
          event_id: _key,
          is_enabled: form.value.events[_key]
        };
      });

      mutate({ input })
        .then(() => {
          isFormUpdated.value = true;
          refetchUserNotifications();
        })
        .catch(() => {
          onClose();
          toast.error(root.$i18n.t('common.errors.something_wrong'));
        });
    };

    const onClose = (): void => {
      isFormUpdated.value = false;
    };

    const isChangesSaved = (): boolean => {
      return isFormUpdated.value;
    };

    return {
      adminNotifications,
      authNotifications,
      bookingNotifications,
      form,
      locationNotifications,
      EventScope,
      EventNotificationType,
      hasChanges,
      isChangesSaved,
      onClose,
      onRevertChanges,
      onSaveChanges
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.notifications {
  &__title {
    text-align: center;
  }

  &__description {
    @include mixins.font-18px-24lh-Regular;
    margin: 20px 0;
    text-align: justify;
  }

  &__subtitle {
    text-align: center;
  }

  &__steps {
    border-left: var.$border-2-blue-2;
    margin: 20px 0;
    list-style-type: none;

    &__view,
    &__toggle,
    &__save {
      margin: 10px 0 10px 10px;
    }
  }

  &__footer {
    margin-top: 20px;
    text-align: justify;
  }

  &__form {
    &__events-list {
      .input-header {
        text-align: center;
        margin: 20px 0 10px 0;
      }

      .form-checkbox::v-deep {
        .label {
          @media #{var.$small} {
            gap: 20px;
          }

          .row {
            @media #{var.$small} {
              flex-direction: column;
              gap: 20px;
            }

            .label-text {
              @media #{var.$small} {
                width: 100%;
              }
            }
          }
        }
      }
    }
  }

  &__legend {
    display: flex;
    flex-direction: row;
    gap: 10px;
    justify-content: center;
    margin: 40px 0;

    i {
      margin-right: 10px;
      font-weight: 900;
      color: var.$dark-3;
    }
  }
}
</style>
