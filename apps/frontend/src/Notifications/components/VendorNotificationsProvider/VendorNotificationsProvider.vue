<template>
  <div>
    <slot
      v-if="
        (data.NOTIFICATION && data.NOTIFICATION.length) ||
        (data.ACTION && data.ACTION.length)
      "
      :notifications="data.NOTIFICATION"
      :actions="data.ACTION"
      :dayOverview="data.DAY_OVERVIEW && data.DAY_OVERVIEW[0]"
    />
    <section v-else-if="!loading" class="vendor-notifications__not-found">
      <div class="vendor-notifications__not-found-heading">
        <p class="vendor-notifications__not-found-title">
          {{
            $t(
              `notifications.overview.not_found.${
                venueId ? 'vendor' : 'customer'
              }.title`
            )
          }}
        </p>
        <p class="vendor-notifications__not-found-description">
          {{ $t('notifications.overview.not_found.vendor.description') }}
        </p>
      </div>

      <img
        class="vendor-notifications__not-found-image"
        :src="require('./images/image.svg')"
        loading="lazy"
        alt=""
      />
    </section>
  </div>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  reactive,
  watch,
  SetupContext
} from '@vue/composition-api';
import {
  EventNotification,
  EventNotificationName,
  EventNotificationType,
  useVendorNotificationsQuery,
  VendorNotificationsQuery,
  VendorNotificationsQueryVariables
} from '@/generated-types/graphql.types';
import groupBy from 'lodash/groupBy';
import remove from 'lodash/remove';
import {
  UseQueryReturn,
  UseQueryOptions
} from '@vue/apollo-composable/dist/useQuery';

export default defineComponent({
  props: {
    venueId: {
      type: Number,
      default: null
    }
  },
  setup(props: any, context: SetupContext) {
    const { emit } = context;

    const queryVariables = reactive<VendorNotificationsQueryVariables>({
      venueId: props.venueId
    });
    const queryOptions = reactive<
      UseQueryOptions<
        VendorNotificationsQuery,
        VendorNotificationsQueryVariables
      >
    >({
      enabled: false,
      fetchPolicy: 'network-only'
    });

    const {
      result,
      onResult,
      loading,
      refetch
    }: UseQueryReturn<
      VendorNotificationsQuery,
      VendorNotificationsQueryVariables
    > = useVendorNotificationsQuery(queryVariables, queryOptions);

    /**
     * Watching props venueId changes to run the useVendorNotificationsQuery
     */
    watch(
      () => props.venueId,
      () => {
        if (props.venueId) {
          queryVariables.venueId = props.venueId;
          queryOptions.enabled = true;
          refetch(queryVariables);
        }
      },
      { immediate: true }
    );

    const events = computed<>(() => {
      if (!result.value?.get_notifications) return [];

      return result.value.get_notifications.filter(
        (notification: EventNotification) => notification && !notification.is_deleted
      );
    })

    const data = computed(() => {
      const notifications = groupBy(events.value, (event: EventNotification) => event?.event_type);
      const dayOverview = remove(
        notifications.NOTIFICATION,
        notification =>
          notification?.event_name === EventNotificationName.DayOverview
      );
      return {
        ...notifications,
        DAY_OVERVIEW: dayOverview
      } as { [P in EventNotificationType]: EventNotification[] } & {
        DAY_OVERVIEW: EventNotification[];
      };
    });

    onResult(() => {
      emit('loaded', {
        notifications: data.value.NOTIFICATION,
        actions: data.value.ACTION
      });
    });

    return {
      data,
      loading
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.vendor-notifications {
  &__not-found {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 14px 0;
    border-bottom: var.$border-1-dark-4;

    @media #{var.$small} {
      flex-direction: column;
    }

    &-title {
      @include mixins.font-20px-26lh-Regular;
      color: var.$dark-1;
      margin-bottom: 4px;
    }
    &-description {
      @include mixins.font-18px-24lh-Regular;
      color: var.$dark-2;
    }

    &-heading {
      @media #{var.$small} {
        padding-bottom: 20px;
      }
    }
  }
}
</style>
