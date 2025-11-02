<template>
  <div class="organisation">
    <OrganisationDetailsPage is-profile-page />
  </div>
</template>
<script lang="ts">
import OrganisationDetailsPage from '@/pages/vendor/onboarding/organisation-details/OrganisationDetailsPage.vue';
import { defineComponent } from '@vue/composition-api';

export default defineComponent({
  components: {
    OrganisationDetailsPage
  }
});
</script>
<style lang="scss" scoped>
.organisation {
  .organisation-details {
    display: none;
    h1 {
      display: none;
    }
  }
}
</style>
