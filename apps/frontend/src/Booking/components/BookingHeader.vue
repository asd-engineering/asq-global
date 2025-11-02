<template>
  <div class="page booking-header">
    <Breadcrumbs :links="links" />
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  watch,
  SetupContext
} from '@vue/composition-api';
import Breadcrumbs from '@/components/Breadcrumbs.vue';
import { StepLink } from '@/components/component.types';
import { match, compile } from 'path-to-regexp';
import { BookingRoutes } from '@/Booking/booking.const';

const steps: Array<StepLink & { params?: any }> = [
  {
    /** TODO: add edit booking link later */
    to: 'search',
    title: 'booking.header.select',
    disabled: true,
    isStatic: true
  },
  {
    to: `${BookingRoutes.BOOKING}/:bookingId`,
    title: 'booking.header.meeting',
    disabled: true,
    isStatic: true
  },
  {
    to: `${BookingRoutes.BOOKING}/:bookingId/${BookingRoutes.SUMMARY}`,
    title: 'booking.header.direct',
    disabled: true,
    isStatic: true
  }
];
export default defineComponent({
  components: {
    Breadcrumbs
  },
  setup(_: any, context: SetupContext) {
    const { root } = context;
    let links = ref(steps);

    watch(
      () => root.$route,
      () => {
        let params = {};
        links.value = steps.reduceRight((acc, { to, ...item }) => {
          const prefix = root.$route.params.locale
            ? `/${root.$route.params.locale}/`
            : '/';
          const matcher = match(prefix + to);
          const matched = matcher(root.$route.fullPath);
          if (matched) {
            Object.assign(params, matched.params);
          }
          const prevState = acc[0]?.disabled ?? true;
          const disabled = prevState ? !matched : prevState;
          const link = {
            ...item,
            to: disabled ? to : compile(to)(params),
            disabled
          };
          return new Array<StepLink>().concat(link, acc);
        }, new Array<StepLink>());
      },
      { immediate: true }
    );

    return {
      links
    };
  }
});
</script>

<style lang="scss" scoped>
.booking-header {
  box-sizing: border-box;
  margin-bottom: 10px;
}
</style>
