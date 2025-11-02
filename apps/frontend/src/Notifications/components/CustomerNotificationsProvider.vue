<template>
  <div class="customer-notifications">
    <div v-if="loading"><PageLoadingBar /></div>
    <template
      v-if="
        (data.NOTIFICATION && data.NOTIFICATION.length) ||
        (data.ACTION && data.ACTION.length)
      "
    >
      <h1>{{ $t('notifications.overview.title') }}</h1>
      <slot :notifications="data.NOTIFICATION" :actions="data.ACTION" />
    </template>

    <section v-else-if="!loading" class="customer-notifications__not-found">
      <img
        src="https://media.asq.global/gallery/assets/common/city_bg.png?tr=w-413,h-311"
        loading="lazy"
        alt="City background"
      />
      <h1>{{ $t('notifications.overview.not_found.customer.title') }}</h1>
      <p>{{ $t('notifications.overview.not_found.customer.description') }}</p>
    </section>
  </div>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  SetupContext,
  reactive
} from '@vue/composition-api';
import {
  EventNotification,
  EventNotificationName,
  EventNotificationType,
  useCustomerNotificationsQuery,
  CustomerNotificationsQuery,
  CustomerNotificationsQueryVariables
} from '@/generated-types/graphql.types';
import groupBy from 'lodash/groupBy';
import PageLoadingBar from '@/shared/components/PageLoadingBar.vue';
import {
  UseQueryReturn,
  UseQueryOptions
} from '@vue/apollo-composable/dist/useQuery';

export default defineComponent({
  components: {
    PageLoadingBar
  },
  setup(_: unknown, context: SetupContext) {
    const { emit } = context;

    const queryOptions = reactive<
      UseQueryOptions<
        CustomerNotificationsQuery,
        CustomerNotificationsQueryVariables
      >
    >({
      fetchPolicy: 'network-only'
    });
    const {
      result,
      onResult,
      loading
    }: UseQueryReturn<
      CustomerNotificationsQuery,
      CustomerNotificationsQueryVariables
    > = useCustomerNotificationsQuery(queryOptions);

    const events = computed(() =>
      result.value?.get_notifications?.filter(
        notification => notification && !notification.is_deleted
      )
    );

    const data = computed(() => {
      const notifications = groupBy(events.value, event => event?.event_type);

      return {
        ...notifications,
        NOTIFICATION: notifications.NOTIFICATION?.filter(
          notification =>
            notification?.event_name !== EventNotificationName.DayOverview
        )
      } as { [P in EventNotificationType]: EventNotification[] };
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

.customer-notifications {
  &__not-found {
    text-align: center;
    padding: 40px;
    display: flex;
    flex-direction: column;
    align-content: center;
    align-items: center;
    gap: 25px;

    img {
      width: 100%;
      max-width: 430px;
    }
    p {
      margin-top: 10px;
      @include mixins.font-18px-24lh-Regular;
      color: var.$dark-2;
    }
  }
}
</style>
