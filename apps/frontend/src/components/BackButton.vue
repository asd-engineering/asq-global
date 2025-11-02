<template>
  <RoundedButton class="back" @click="back">
    <i class="fa-solid fa-arrow-left fa-xs" />
    <span style="margin-left: 8px">{{ $t('common.back') }}</span>
  </RoundedButton>
</template>

<script lang="ts">
import { defineComponent, SetupContext } from '@vue/composition-api';
import RoundedButton from '@/shared/components/form/RoundedButton.vue';
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';

export default defineComponent({
  components: {
    RoundedButton
  },
  props: {
    fallback: {
      type: String,
      default: ''
    }
  },
  setup(props: any, context: SetupContext) {
    const { root } = context;
    const back = (): void => {
      const locale = root.$route.params.locale || '';
      const prefix = locale ? `${locale}-` : '';
      if (props.fallback) {
        const params = ROUTE_LIST_NAMES[props.fallback]
          ? { name: `${prefix}${ROUTE_LIST_NAMES[props.fallback]}` }
          : { path: props.fallback };
        globalThis.$router.push(params);
      } else globalThis.$router.back();
    };

    return {
      back
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
.back {
  margin-bottom: 45px;

  @media #{var.$small} {
    margin-top: 30px;
    margin-bottom: 10px;
  }
  &:hover {
    background-color: var.$dark-4;
    box-shadow: var.$shadow-dark-2;
  }
}
</style>
