<template>
  <div class="success-page-container">
    <h1>{{ $t('space.success_page.label_header') }}</h1>
    <h1>{{ $t('space.success_page.label_header_2') }}</h1>
    <div class="result-popup">
      <p class="info">
        {{ $t('space.success_page.label_sub_header') }}
      </p>
      <div class="action">
        <img src="/img/vendor/space_created.png" alt="bg" loading="lazy" />
        <section v-if="!information || !information.iban">
          <h4 class="add-details">
            {{ $t('space.success_page.label_add_details') }}
          </h4>
          <p class="details-info info">
            {{ $t('space.success_page.label_details_text') }}
          </p>
          <div class="cta">
            <router-link :to="useGetLocalizedPath('profile/payout')">
              <WMButton
                icon-class-name="fa-solid fa-piggy-bank fa-lg"
                class="continue"
                straight
              >
                <span style="margin-left: 5px">{{
                  $t('space.success_page.button_label')
                }}</span>
              </WMButton>
            </router-link>
          </div>
          <SkipLinks
            :label="$t('space.success_page.label_do_later')"
            :link-label="$t('space.success_page.link_label')"
            :link="useGetLocalizedPath('vendor/spaces')"
          />
        </section>
        <section v-else>
          <div class="cta">
            <router-link :to="useGetLocalizedPath('vendor/spaces')">
              <WMButton
                icon-class-name="fa-solid fa-arrow-right fa-lg"
                class="continue"
                straight
              >
                <span style="margin-left: 5px">{{
                  $t('space.details.button_label_primary')
                }}</span>
              </WMButton>
            </router-link>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, computed, onMounted } from '@vue/composition-api';
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import SkipLinks from '@/shared/components/SkipLinks.vue';
import { useOrganizationBankQuery } from '@/generated-types/graphql.types';
import { useGetLocalizedPath } from '@/util/globalHelpers';

export default defineComponent({
  name: 'SpaceSuccessPage',
  components: {
    SkipLinks
  },
  setup() {
    const { result: organizationBank } = useOrganizationBankQuery();
    const information = computed(
      () => organizationBank?.value?.fetch_iban_details
    );

    onMounted(() => {
      localStorage.removeItem('createdVenueId');
      globalThis.$store.commit('$_vendor/CLEAN_SPACE_DATA');
    });

    return {
      information,
      ROUTE_LIST_NAMES,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
.success-page-container {
  text-align: center;

  .result-popup {
    p {
      margin-top: 15px;
    }
  }

  .info {
    font-size: 16px;
    line-height: 22px;
  }

  .add-details {
    font-size: 18px;
    line-height: 24px;
  }

  .details-info {
    max-width: 350px;
    margin: 0 auto;
  }

  .cta {
    width: 271px;
    margin: 24px auto;
  }
}
</style>
