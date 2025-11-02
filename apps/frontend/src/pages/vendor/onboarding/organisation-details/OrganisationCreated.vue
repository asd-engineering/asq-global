<template>
  <div class="organisation-created">
    <img
      src="https://media.asq.global/gallery/assets/common/city_bg.png?tr=w-413,h-311"
      alt="City background"
      loading="lazy"
    />
    <div class="text">
      <h1>
        {{ $t('onboarding.organisation_details.organisation_created.title') }}
      </h1>
      <span>
        {{
          $t('onboarding.organisation_details.organisation_created.subtitle')
        }}
      </span>
    </div>
    <div class="actions">
      <WMButton
        icon-class-name="fa-solid fa-arrow-right fa-lg"
        @click="continueOnboarding"
      >
        <span style="margin-left: 5px">
          {{
            $t(
              'onboarding.organisation_details.organisation_created.continue_button'
            )
          }}
        </span>
      </WMButton>
      <WMButton icon-class-name="fa-solid fa-user fa-lg" @click="goToProfile">
        <span style="margin-left: 5px">
          {{
            $t(
              'onboarding.organisation_details.organisation_created.profile_button'
            )
          }}
        </span>
      </WMButton>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';

export default defineComponent({
  setup() {
    const continueOnboarding = (): void => {
      globalThis.$router.push({ name: ROUTE_LIST_NAMES.ONBOARDING.VENUE.MAIN });
    };

    const goToProfile = (): void => {
      globalThis.$router.push({ name: ROUTE_LIST_NAMES.PROFILE.ORGANISATION });
    };

    return {
      continueOnboarding,
      goToProfile
    };
  }
});
</script>
<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.organisation-created {
  margin-top: -82px;
  display: flex;
  width: 100%;
  flex-direction: column;
  text-align: center;
  align-items: center;

  .text {
    width: 370px;

    span {
      font-size: 18px;
      margin-top: 16px;
      color: var.$dark-2;
    }
  }

  img {
    width: 424px;
    height: 319px;
    margin-bottom: 10px;
  }

  button {
    margin-top: 28px;
    width: auto;
  }
  .actions {
    display: flex;
    button {
      width: 150px;
      margin: 20px;
    }
  }
}
</style>
