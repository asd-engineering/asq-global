<template>
  <div class="page organisation-pages-header">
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

const steps: Array<StepLink & { params?: any }> = [
  {
    to: '',
    title: 'geo_pages.breadcrumbs.home',
    disabled: false,
    isStatic: true
  },
  {
    to: 'organisation',
    title: 'company_pages.breadcrumbs.organisation',
    disabled: true,
    isStatic: true
  },
  {
    to: '#',
    title: 'company_pages.breadcrumbs.all_venues',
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
    let links = ref<StepLink[]>(steps);

    watch(
      () => root.$route,
      () => {
        const { hash, slug } = root.$route.params;
        const { location } = root.$route.query;
        if (slug) {
          links.value[1].to = `organisation/${hash}/${slug}`;
          links.value[1].title = slug
            .replaceAll('-amp-', ' & ')
            .replaceAll('-dot-', '.')
            .replaceAll('-', ' ');
          links.value[1].disabled = false;
          links.value[1].isStatic = false;
        } else {
          links.value[1].disabled = true;
          links.value[1].isStatic = true;
        }
        if (location && location !== 'all') {
          links.value[2].to = `organisation/${hash}/${slug}?location=${location}`;
          links.value[2].title = location;
          links.value[2].disabled = false;
          links.value[2].isStatic = false;
        } else {
          links.value[2].disabled = true;
          links.value[2].title = globalThis.$i18n.t(
            'company_pages.breadcrumbs.all_venues'
          );
          links.value[2].isStatic = false;
        }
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
@use 'src/shared/scss/base/var';

.organisation-pages-header {
  box-sizing: border-box;
  margin-bottom: 10px;
  @media #{var.$small} {
    margin-bottom: 0;
  }
}
</style>
