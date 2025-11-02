<template>
  <section>
    <ListWithMore
      v-if="availableSpaceServices.default.length"
      :list="availableSpaceServices.default"
      type="facility"
      :model-prop-name="'system_service_name'"
      :title="$t('customer.space.default_facilities')"
      colored-title
      :list-type="'service'"
    />
    <ListWithMore
      v-if="availableSpaceServices.onDemand.length"
      id="facilities"
      :list="availableSpaceServices.onDemand"
      :title="$t('customer.space.additional_facilities.title')"
      colored-title
      type="facility"
      :has-slots-been-selected="hasSlotsBeenSelected"
      :list-type="'demand'"
      :remove-demand="removeItemCallback"
      :update-demand="updateItemCallback"
    />
    <ListWithMore
      v-if="
        (availableVenueServices.updated &&
          availableVenueServices.facilities.length) ||
        (!availableVenueServices.updated && staticServices.facilities.length)
      "
      :list="
        availableVenueServices.updated
          ? availableVenueServices.facilities
          : staticServices.facilities
      "
      :errors="availability.errors"
      :title="$t('customer.space.additional_facilities.venue_list_label')"
      colored-title
      type="facility"
      :has-slots-been-selected="hasSlotsBeenSelected"
      :list-type="'demand'"
      :remove-demand="removeItemCallback"
      :update-demand="updateItemCallback"
    />
    <ListWithMore
      v-if="
        (availableVenueServices.updated &&
          availableVenueServices.catering.length) ||
        (!availableVenueServices.updated && staticServices.catering.length)
      "
      :list="
        availableVenueServices.updated
          ? availableVenueServices.catering
          : staticServices.catering
      "
      :title="$t('customer.space.catering.title')"
      colored-title
      type="catering"
      :has-slots-been-selected="hasSlotsBeenSelected"
      :list-type="'demand'"
      :remove-demand="removeItemCallback"
      :update-demand="updateItemCallback"
    />
  </section>
</template>

<script lang="ts">
import {
  defineComponent,
  watch,
  computed,
  reactive,
  toRefs
} from '@vue/composition-api';
import ListWithMore from '@/Space/components/ListWithMore.vue';
import {
  AvailableSpaceServices,
  AvailableVenueServices,
  StaticVenueServices
} from '@/Space/space.state';
import {
  OrderItemType,
  SpaceServiceBalance,
  SystemServiceType
} from '@/generated-types/graphql.types';
import { Nullable } from '@/typings/global';
import {
  IBookingSummary,
  IOrderItem,
  ExtendedVenueService,
  ExtendedSpaceService
} from '@/Space/space.types';

export default defineComponent({
  name: 'SpaceFacilities',
  components: {
    ListWithMore
  },
  props: {
    bookingSummary: {
      type: Object as () => IBookingSummary,
      required: true
    },
    removeItemCallback: {
      type: Function,
      required: true
    },
    hasSlotsBeenSelected: {
      type: Boolean,
      required: true
    },
    spaceServiceBalance: {
      type: Array as () => SpaceServiceBalance[],
      default: () => [] as SpaceServiceBalance[]
    },
    spaceServices: {
      type: Array as () => ExtendedSpaceService[],
      default: () => [] as ExtendedSpaceService[]
    },
    venueServices: {
      type: Array as () => ExtendedVenueService[],
      default: () => [] as ExtendedVenueService[]
    },
    updateItemCallback: {
      type: Function,
      required: true
    }
  },
  setup(props: unknown) {
    const availableSpaceServices = new AvailableSpaceServices().services;
    const availableFacilities = computed(() => {
      return (props.spaceServiceBalance
        .filter(Boolean)
        .map((service: SpaceServiceBalance) => {
          const venueService =
            service.venue_service as Nullable<ExtendedVenueService>;
          if (venueService) {
            venueService.remaining_inventory = service.remaining_inventory as
              | number
              | null;
          }
          return venueService;
        }) || []) as ExtendedVenueService[];
    });
    const { bookingSummary } = toRefs(props);

    const staticServices = computed<{
      facilities: ExtendedVenueService[];
      catering: ExtendedVenueService[];
    }>(() => {
      return {
        facilities: props.venueServices.filter(
          (service: ExtendedVenueService) =>
            service.system_service_type === SystemServiceType.Facility
        ),
        catering: props.venueServices.filter(
          (service: ExtendedVenueService) =>
            service.system_service_type === SystemServiceType.Catering
        )
      };
    });
    const staticVenueServices = new StaticVenueServices().services;
    const availableVenueServices = new AvailableVenueServices().services;

    const availability = reactive<{ errors: any[] }>({
      errors: []
    });

    /**
     * @description
     * Restore all services that were selected by the user.
     * There are 2 places where selected services can be stored:
     * - localStorage in case when user returns to update the booking; services are unpacked into the bookingSummary
     *   (see bookingSummaryClass.getCachedSummary);
     * - URL query in case when user opens the space page with saved or shared link;
     */
    const restoreSelectedServices = (): void => {
      const selectedServices = bookingSummary.value.order.order_items.filter(
        (item: IOrderItem) => item.order_item_type === OrderItemType.Service
      );

      [
        ...availableVenueServices.facilities,
        ...availableVenueServices.catering,
        ...availableSpaceServices.default,
        ...availableSpaceServices.onDemand
      ].forEach((service: ExtendedVenueService) => {
        const selectedService = selectedServices.find(
          (item: IOrderItem) => item.reference_id === service.system_service_id
        );

        service.selected = selectedService ? selectedService.quantity : 0;
      });
      return;
    };

    /**
     * Sets initial values for available default space services
     */
    watch(
      () => props.spaceServices,
      () => {
        availableSpaceServices.default = props.spaceServices.filter(
          (service: ExtendedSpaceService) => !service.is_on_demand
        ) as ExtendedVenueService[];
        availableSpaceServices.onDemand = props.spaceServices.filter(
          (service: ExtendedSpaceService) => service.is_on_demand
        ) as ExtendedVenueService[];
        availableVenueServices.facilities = [
          ...staticServices.value.facilities
        ];
        availableVenueServices.catering = [...staticServices.value.catering];
      },
      { immediate: true }
    );

    watch(
      () => props.spaceServiceBalance,
      () => {
        if (!props.spaceServiceBalance.length) return;

        availableSpaceServices.onDemand = props.spaceServices
          .filter((service: ExtendedSpaceService) =>
            availableFacilities.value.find(
              (availableService: ExtendedVenueService) =>
                availableService.system_service_id ===
                  service.system_service_id && availableService.is_on_demand
            )
          )
          .map((service: ExtendedSpaceService) =>
            availableFacilities.value.find(
              (availableService: ExtendedVenueService) =>
                availableService.system_service_id === service.system_service_id
            )
          )
          .filter(Boolean) as ExtendedVenueService[];

        availableVenueServices.facilities = staticVenueServices.facilities
          .filter((service: ExtendedVenueService) =>
            availableFacilities.value.find(
              (availableService: ExtendedVenueService) =>
                availableService.system_service_id === service.system_service_id
            )
          )
          .map((service: ExtendedVenueService) =>
            availableFacilities.value.find(
              (availableService: ExtendedVenueService) =>
                availableService.system_service_id === service.system_service_id
            )
          )
          .filter(Boolean) as ExtendedVenueService[];

        availableVenueServices.catering = staticVenueServices.catering
          .filter((service: ExtendedVenueService) =>
            availableFacilities.value.find(
              (availableService: ExtendedVenueService) =>
                availableService.system_service_id === service.system_service_id
            )
          )
          .map((service: ExtendedVenueService) =>
            availableFacilities.value.find(
              (availableService: ExtendedVenueService) =>
                availableService.system_service_id === service.system_service_id
            )
          )
          .filter(Boolean) as ExtendedVenueService[];

        availableVenueServices.updated = true;
        restoreSelectedServices();
      },
      { immediate: true }
    );

    watch(
      () => staticServices.value,
      () => {
        if (!staticServices.value) return;

        staticVenueServices.facilities = staticServices.value.facilities;
        staticVenueServices.catering = staticServices.value.catering;
      },
      { immediate: true }
    );

    const mandatoryServiceIds = computed<number[]>(() => {
      return [
        ...availableVenueServices.catering,
        ...availableVenueServices.facilities,
        ...availableSpaceServices.onDemand
      ]
        .filter(service => service && service.is_mandatory)
        .map(service => service && service.system_service_id)
        .sort((a, b) => a - b);
    });

    const checkMandatory = (): number[] => {
      if (!bookingSummary.value.order.order_items.length) {
        return [];
      }

      const bookedServiceIds = bookingSummary.value.order.order_items
        .filter(
          (item: IOrderItem) => item.order_item_type === OrderItemType.Service
        )
        .map((item: IOrderItem) => item.reference_id)
        .sort((a, b) => a - b);

      const missingMandatoryIds = mandatoryServiceIds.value.filter(
        (id: number) => !bookedServiceIds.includes(id)
      );

      if (missingMandatoryIds.length) {
        return missingMandatoryIds;
      }
      return [];
    };

    return {
      availability,
      availableSpaceServices,
      availableVenueServices,
      staticServices,
      checkMandatory
    };
  }
});
</script>

<style scoped lang="scss"></style>
