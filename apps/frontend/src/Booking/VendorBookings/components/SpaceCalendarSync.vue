<template>
  <div class="space-calendar-sync">
    <img
      v-if="$mq && !$mq.phone"
      class="space-calendar-sync__thumbnail"
      :src="thumbnail"
      alt="space thumbnail"
      loading="lazy"
    />
    <div v-if="error" class="error">
      {{ $t('calendar.errors.general_error') }}
    </div>
    <div v-if="loading && !error" class="selector-mode-loading">
      {{ $t('calendar.calendar_sync.warning_text') }}
    </div>
    <div
      v-if="providerSelect && !error"
      class="space-calendar-sync__provider-select"
    >
      <WMButton
        v-for="p in PROVIDERS"
        :key="p.name"
        :title="$t(`calendar.provider.${p.name}`)"
        color="accent"
        @click.prevent="syncSpace(p.name)"
      >
        <img :src="`/img/icons/${p.icon}`" :alt="p.name" loading="lazy" />
      </WMButton>
      <WMButton
        color="accent"
        icon-class-name="fa-solid fa-arrow-left fa-xs"
        @click="selectProvider"
      >
        <span style="margin-left: 5px">{{ $t('common.back') }}</span>
      </WMButton>
    </div>
    <div v-if="mode === 'selector' && !error" class="selector-mode">
      <div v-if="userCalendars" class="selector-mode__calendar-selector">
        <WMSelect
          v-model="calendarSelected"
          :placeholder="
            $t('calendar.calendar_sync.select_placeholder')
          "
          inline
          :dropdown-data="[
            ...userCalendars,
            ...[
              {
                label: `${$t('calendar.calendar_sync.create_calendar_label')}`,
                value: 1,
                icon: '/img/icons/plus.png'
              }
            ]
          ]"
        />
        <div class="helper">
          {{ $t('calendar.calendar_sync.helper_text') }}
        </div>
      </div>
      <div v-else class="selector-mode-loading">
        {{ $t('calendar.calendar_sync.loading') }}
      </div>
      <div class="selector-mode__actions">
        <WMButton
          small
          :disabled="!calendarSelected"
          :icon-class-name="!calendarSelected ? '' : 'fa-solid fa-rotate fa-sm'"
          @click="synchronize"
        >
          <span :style="!calendarSelected ? '' : 'margin-left: 5px'">{{
            $t('calendar.calendar_sync.buttons.synchronize')
          }}</span>
        </WMButton>
        <WMButton
          small
          color="accent"
          icon-class-name="fa-solid fa-arrow-left fa-xs"
          @click="cancel"
        >
          <span style="margin-left: 5px">{{
            $t('calendar.calendar_sync.buttons.cancel')
          }}</span>
        </WMButton>
      </div>
    </div>
    <div
      v-if="!providerSelect && mode === 'sync' && !error && !loading"
      class="space-calendar-sync__info"
    >
      <h3>{{ spaceName }}</h3>
    </div>
    <div
      v-if="!providerSelect && mode === 'sync' && !error"
      class="space-calendar-sync__actions"
    >
      <WMButton
        v-if="!loading && !isSynchronized"
        data-gtm="space_calendar_sync_button"
        small
        icon-class-name="fa-solid fa-link fa-sm"
        @click.prevent="selectProvider"
      >
        <span style="margin-left: 5px">{{
          $t('calendar.calendar_sync.buttons.synchronize')
        }}</span>
      </WMButton>
      <WMButton v-if="loading" disabled small>
        {{ $t('calendar.calendar_sync.buttons.pending') }}
        <span class="loader" />
      </WMButton>
      <WMButton
        v-if="!loading && isSynchronized"
        data-gtm="space_calendar_unsubscribe_button"
        small
        color="danger"
        icon-class-name="fa-solid fa-link-slash fa-sm"
        @click.prevent="unsubscribe"
      >
        <span style="margin-left: 5px">{{
          $t('calendar.calendar_sync.buttons.unsubscribe')
        }}</span>
      </WMButton>
      <div
        v-if="provider && !loading"
        class="space-calendar-sync__actions-label"
      >
        <div v-if="!isSynchronized">
          {{
            $t('calendar.calendar_sync.last_sync', {
              provider: getProviderName()
            })
          }}
          <br />
          {{ ' ' + lastSyncTs }}
        </div>
        <div v-else>
          {{
            $t('calendar.calendar_sync.synced_with', {
              provider: getProviderName()
            })
          }}
          {{ calendarName }}
        </div>
      </div>
    </div>
    <div v-if="mode === 'unsubscribe' && !error" class="unsubscribe-mode">
      <div class="unsubscribe-mode__calendar-selector">
        <WMRadio
          id="pass"
          class="radio"
          :checked="!forceUnsubscribe"
          :value="!forceUnsubscribe"
          @input="forceUnsubscribe = false"
          >{{ $t('calendar.calendar_sync.unsubscribe_option_one') }}
        </WMRadio>
        <WMRadio
          id="force"
          class="radio"
          :value="forceUnsubscribe"
          :checked="forceUnsubscribe"
          @input="forceUnsubscribe = true"
          >{{ $t('calendar.calendar_sync.unsubscribe_option_two') }}
        </WMRadio>
        <WMCheckbox
          v-model="unsubscribeValidation"
          size="small"
          :inline="false"
          :label="$t('calendar.calendar_sync.unsubscribe_checkbox')"
        />
      </div>
      <div class="unsubscribe-mode__actions">
        <WMButton
          small
          :disabled="!unsubscribeValidation || loading"
          color="danger"
          icon-class-name="fa-solid fa-link-slash fa-sm"
          @click="unlinkSpace"
        >
          <span style="margin-left: 5px">{{
            $t('calendar.calendar_sync.buttons.unsubscribe')
          }}</span>
        </WMButton>
        <WMButton
          small
          color="accent"
          icon-class-name="fa-solid fa-arrow-left fa-sm"
          @click="cancel"
        >
          <span style="margin-left: 5px">{{
            $t('calendar.calendar_sync.buttons.cancel')
          }}</span>
        </WMButton>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  ref,
  SetupContext
} from '@vue/composition-api';
import { dateString } from '@/util/dates';
import { parseJwt } from '@/util/utils';
import {
  AuthCalendarMutation,
  AuthCalendarMutationVariables,
  useAuthCalendarMutation,
  CreateSpaceCalendarMutation,
  CreateSpaceCalendarMutationVariables,
  useCreateSpaceCalendarMutation,
  SyncSpaceCalendarMutation,
  SyncSpaceCalendarMutationVariables,
  useSyncSpaceCalendarMutation,
  GetExternalCalendarsQuery,
  GetExternalCalendarsQueryVariables,
  useGetExternalCalendarsQuery,
  UnlinkSpaceCalendarMutation,
  UnlinkSpaceCalendarMutationVariables,
  useUnlinkSpaceCalendarMutation,
  CalendarProviderType,
  GetCalendarPermissionsMutation,
  GetCalendarPermissionsMutationVariables,
  useGetCalendarPermissionsMutation,
  Space,
  Calendar
} from '@/generated-types/graphql.types';
import { PROVIDERS } from '@/Booking/VendorBookings/const';
import { Nullable, Undefined } from '@/typings/global';
import { UseMutationReturn } from '@vue/apollo-composable/dist/useMutation';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';

export default defineComponent({
  props: {
    space: {
      type: Object as () => Space,
      default: () => {}
    },
    code: {
      type: String,
      default: ''
    },
    state: {
      type: String,
      default: ''
    },
    venue: {
      type: Number,
      default: null
    },
    codeLoaded: {
      type: Boolean,
      default: false
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const {
      mutate: authCalendar
    }: UseMutationReturn<AuthCalendarMutation, AuthCalendarMutationVariables> =
      useAuthCalendarMutation();
    const {
      mutate: createCalendar
    }: UseMutationReturn<
      CreateSpaceCalendarMutation,
      CreateSpaceCalendarMutationVariables
    > = useCreateSpaceCalendarMutation();
    const {
      mutate: syncCalendar
    }: UseMutationReturn<
      SyncSpaceCalendarMutation,
      SyncSpaceCalendarMutationVariables
    > = useSyncSpaceCalendarMutation();
    const {
      mutate: unlinkCalendar
    }: UseMutationReturn<
      UnlinkSpaceCalendarMutation,
      UnlinkSpaceCalendarMutationVariables
    > = useUnlinkSpaceCalendarMutation();
    const {
      mutate: getPermissions
    }: UseMutationReturn<
      GetCalendarPermissionsMutation,
      GetCalendarPermissionsMutationVariables
    > = useGetCalendarPermissionsMutation();

    const loading = ref<Undefined<boolean>>(false);
    const isSynchronized = ref<Undefined<boolean>>(false);
    const calendarName = ref<Undefined<string>>('');
    const provider = ref<Undefined<Nullable<string>>>(undefined);
    const validCode = ref<Undefined<boolean>>(true);
    const providerSelect = ref<boolean>(false);
    const lastSyncTs = ref<Undefined<Nullable<string>>>(undefined);
    const mode = ref<Undefined<string>>('sync');
    const calendarSelected = ref<Nullable<number>>(null);
    const providerIcon = ref<Undefined<string>>(undefined);
    const _input = ref<{
      auth_code?: string;
      provider_name?: CalendarProviderType;
      space_id?: number;
    }>({ auth_code: undefined, provider_name: undefined, space_id: undefined });
    const unsubscribeValidation = ref<boolean>(false);
    const forceUnsubscribe = ref<boolean>(false);
    const error = ref<boolean>(false);
    const userCalendars = ref<
      { label: Nullable<string>; value: Nullable<string>; icon: string }[]
    >([]);

    const thumbnail = computed<string>(
      () => `${props.space?.space_images[0].image_url}/tr:w-125`
    );
    const spaceName = computed<string>(
      () => props.space?.internal_name || props.space?.space_name
    );
    const calendar = computed<Undefined<Nullable<Calendar>>>(
      () => props.space?.space_calendars?.[0]
    );
    const spaceId = computed<number>(() => props.space.space_id);

    if (calendar.value) {
      isSynchronized.value = calendar.value.is_synchronized;
      calendarName.value = calendar.value.calendar_name;
      provider.value = calendar.value.provider_name;
      lastSyncTs.value = dateString(
        calendar.value?.ts_last_sync,
        globalThis.$timezone
      );
    }

    const selectProvider = (): void => {
      providerSelect.value = !providerSelect.value;
    };

    const syncSpace = (provider: CalendarProviderType): void => {
      authCalendar(
        {
          input: { space_id: spaceId.value, provider_name: provider }
        },
        {}
      )
        .then(res => {
          const link = res?.data?.get_calendar_auth_code_link?.auth_code_link;
          if (link) window.location.href = link;
        })
        .catch(() => (error.value = true));
    };

    const unlinkSpace = (): void => {
      unlinkCalendar(
        {
          space_id: spaceId.value,
          has_rollback_selected: forceUnsubscribe.value
        },
        {}
      )
        .then(res => {
          isSynchronized.value = res?.data?.unlink_calendar?.is_synchronized;
          provider.value = res?.data?.unlink_calendar?.provider_name;
          const lastSyncedTimestamp = res?.data?.unlink_calendar?.ts_last_sync;

          if (lastSyncedTimestamp)
            lastSyncTs.value = dateString(
              lastSyncedTimestamp,
              globalThis.$timezone
            );
          mode.value = 'sync';
        })
        .catch(() => (error.value = true));
    };

    if (props.code && validCode.value) {
      mode.value = 'selector';
      let state = parseJwt(props.state);
      _input.value = {
        provider_name: state.provider_name,
        space_id: spaceId.value
      };

      if (!props.codeLoaded) {
        _input.value.auth_code = props.code;
      }

      const {
        result,
        onError
      }: UseQueryReturn<
        GetExternalCalendarsQuery,
        GetExternalCalendarsQueryVariables
      > = useGetExternalCalendarsQuery(_input.value, {
        fetchPolicy: 'no-cache'
      });

      onError(() => (error.value = true));

      const calendars = computed<
        { label: Nullable<string>; value: Nullable<string>; icon: string }[]
      >(() => {
        return (
          result?.value?.get_external_calendars_by_provider_name?.map(
            (el: Calendar) => ({
              label: el?.calendar_name,
              value: el?.calendar_id,
              icon: `/img/icons/${getIcon()}`
            })
          ) || []
        );
      });

      userCalendars.value = computed(() => calendars.value);
      providerIcon.value = state.provider_name;
      emit('firstLoad', true);
    }

    const cancel = (): void => {
      mode.value = 'sync';
      emit('firstLoad', false);
    };

    const grantAccess = (calendar: Calendar): void => {
      const __input = {
        space_id: calendar.space_id,
        calendar_id: calendar.calendar_id
      };
      getPermissions(__input)
        .then(res => {
          const link =
            res?.data?.get_extended_calendar_permissions?.auth_code_link;
          if (link) window.location.href = link;
        })
        .catch(() => (error.value = true));
    };

    const synchronize = (): void => {
      mode.value = 'sync';
      loading.value = true;
      if (calendarSelected.value !== 1) {
        syncCalendar(
          {
            ..._input.value,
            ...{
              calendar_id: calendarSelected.value
            }
          },
          {}
        )
          .then(res => grantAccess(res?.data?.sync_space_calendar))
          .catch(() => (error.value = true));
      } else {
        createCalendar(
          {
            ..._input.value,
            ...{ state_token: props.state }
          },
          {}
        )
          .then(res => grantAccess(res?.data?.create_space_calendar))
          .catch(() => (error.value = true));
      }
    };

    const getIcon = (): Undefined<string> => {
      return PROVIDERS.find(el => el.name === providerIcon.value)?.icon;
    };

    const unsubscribe = (): void => {
      mode.value = 'unsubscribe';
    };

    const getProviderName = (): string => {
      return root.$i18n.t(`calendar.provider.${provider.value}`).toString();
    };

    return {
      calendarName,
      calendarSelected,
      error,
      forceUnsubscribe,
      isSynchronized,
      lastSyncTs,
      loading,
      mode,
      provider,
      providerIcon,
      providerSelect,
      spaceName,
      thumbnail,
      unsubscribeValidation,
      userCalendars: computed(() => userCalendars.value.value),
      PROVIDERS,
      cancel,
      getIcon,
      getProviderName,
      selectProvider,
      synchronize,
      syncSpace,
      unlinkSpace,
      unsubscribe
    };
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.space-calendar-sync {
  display: flex;
  border-top: var.$border-1-dark-4;
  padding: 6px 0;
  height: 210px;
  box-sizing: border-box;
  align-items: flex-start;
  position: relative;

  &:last-child {
    border-bottom: var.$border-1-dark-4;
  }
  @media #{var.$small-s} {
    display: block;
  }

  &__provider-select {
    width: 100%;
    display: flex;
    justify-content: space-between;
    padding: 15px 0 15px 30px;
    @media #{var.$small} {
      flex-wrap: wrap;
      padding-left: 10px;
    }

    button {
      @media #{var.$small} {
        margin-right: 10px;
        margin-bottom: 16px;
        padding: 0 14px;
      }
      @media #{var.$small-s} {
        padding: 0 10px;
      }
    }

    img {
      width: 30px;
    }
  }

  &__thumbnail {
    margin-top: 6px;
    height: 84px;
    max-width: 125px;
  }

  &__info,
  &__actions {
    display: flex;
    flex-direction: column;
    justify-content: center;
  }

  &__info {
    padding: 32px 0 0 20px;
    overflow: hidden;
    margin-right: 14px;
    h3 {
      text-overflow: ellipsis;
      white-space: nowrap;
      overflow-x: hidden;
    }

    @media #{var.$small} {
      padding-left: 0;
    }

    @media #{var.$small-s} {
      padding: 28px 0 16px;
    }
  }

  &__actions {
    align-items: flex-end;
    padding-top: 20px;
    flex: 1;

    @media #{var.$small-s} {
      padding: 0;
      align-items: initial;
    }
    &-label {
      margin-top: 10px;
      color: var.$dark-2;

      > div {
        position: absolute;
        left: 50%;
        transform: translateX(-50%);
        bottom: 20px;
        display: flex;
        justify-content: center;
        font-style: italic;
        color: var.$dark-2;
        width: 100%;
        text-align: center;

        @media #{var.$small-s} {
          font-size: 12px;
        }
      }

      &__last-sync {
        display: flex;
        flex-direction: column;
      }
    }
    button {
      height: 44px !important;
    }
  }
  .loader {
    margin-left: 5px;
    padding: 5px;
    border: 5px solid var.$dark-7;
    border-top: 5px solid var.$blue-1;
    border-radius: 50%;
    animation: spin 2s linear infinite;
  }
  @keyframes spin {
    0% {
      transform: rotate(0deg);
    }
    100% {
      transform: rotate(360deg);
    }
  }

  .selector-mode,
  .unsubscribe-mode {
    display: flex;
    width: 100%;
    margin-left: 20px;
    justify-content: space-between;
    @media #{var.$small} {
      flex-direction: column-reverse;
      margin-left: 0;
    }

    &__calendar-selector {
      width: 400px;
      display: flex;
      flex-direction: column;
      @media #{var.$small} {
        width: 100%;
      }

      ::v-deep {
        .ui-select__label {
          @media #{var.$small-s} {
            @include mixins.font-14px-20lh-Medium;
          }
        }
        .ui-select-dropdown {
          overflow-y: scroll;
          height: fit-content;

          .ui-select-option {
            white-space: nowrap;
            @media #{var.$small} {
              padding: 10px;
            }
            @media #{var.$small-s} {
              font-size: 14px;
            }
          }
        }
        .empty {
          margin-right: 20px;
          color: var.$dark-2;
        }
      }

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
            font-size: 16px;
            text-align: left;
            @media (max-width: 540px) {
              font-size: 14px;
            }
            @media #{var.$small-s} {
              font-size: 12px;
            }
          }
        }
      }

      .checkbox {
        padding: 10px 0;
        font-size: 12px;

        ::v-deep .label-text {
          font-size: 16px;
          font-weight: 500;
          @media (max-width: 540px) {
            font-size: 14px;
          }
          @media #{var.$small-s} {
            font-size: 12px;
          }
        }
      }
    }

    &__actions {
      display: flex;
      flex-direction: column;
      margin-top: 6px;
      button:first-child {
        margin-bottom: 15px;
      }

      .ui-button {
        width: 132px;
        @media #{var.$small} {
          &:first-child {
            width: 126px;
          }
          &:last-child {
            width: 118px;
          }
        }
        @media #{var.$small-s} {
          &:last-child {
            width: 98px;
          }
        }
      }

      @media #{var.$small} {
        flex-direction: row-reverse;
        justify-content: space-between;
        margin: 0 0 4px;
        button:first-child {
          margin-bottom: 0;
        }
      }
    }
  }
  .unsubscribe-mode__actions {
    @media #{var.$small} {
      margin-bottom: 8px;
    }
  }

  .error,
  .selector-mode-loading {
    display: flex;
    font-size: 16px;
    padding: 20px;
    color: var.$red-1;
    flex-direction: column;
    justify-content: center;
  }

  .selector-mode-loading {
    color: var.$dark-2;
  }
  .helper {
    font-style: italic;
    color: var.$dark-2;
    @media #{var.$small-s} {
      font-size: 12px;
    }
  }
}
</style>
