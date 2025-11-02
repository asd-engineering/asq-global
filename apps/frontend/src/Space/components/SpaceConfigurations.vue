<template>
  <section>
    <ListWithMore
      v-if="spaceConfigurations.length"
      :list="spaceConfigurations"
      :title="$t('customer.space.configurations.title')"
      colored-title
      :list-type="'configuration'"
      :selected-id="selectedConfigurationId"
      type="configurations"
      :model-prop-name="'configuration_type'"
      @updateConfiguration="onConfigurationUpdate"
    />
  </section>
</template>

<script lang="ts">
import {
  defineComponent,
  computed,
  SetupContext,
  toRefs
} from '@vue/composition-api';
import ListWithMore from '@/Space/components/ListWithMore.vue';
import {
  OrderItemType,
  SpaceConfiguration
} from '@/generated-types/graphql.types';
import { IBookingSummary, IOrderItem } from '@/Space/space.types';

export default defineComponent({
  name: 'SpaceConfigurations',
  components: {
    ListWithMore
  },
  props: {
    bookingSummary: {
      type: Object as () => IBookingSummary,
      required: true
    },
    spaceConfigurations: {
      type: Array as () => SpaceConfiguration[],
      required: true
    }
  },
  setup(props, context: SetupContext) {
    const { emit } = context;
    const { bookingSummary } = toRefs(props);
    const selectedConfigurationId = computed(() => {
      const selectedConfiguration = bookingSummary.value.order.order_items.find(
        (orderItem: IOrderItem) =>
          orderItem.order_item_type === OrderItemType.Configuration
      );

      return selectedConfiguration ? selectedConfiguration.reference_id : null;
    });

    const onConfigurationUpdate = (configuration: SpaceConfiguration): void => {
      emit('configurationUpdated', configuration);
    };

    return {
      selectedConfigurationId,
      onConfigurationUpdate
    };
  }
});
</script>

<style scoped lang="scss"></style>
