<template>
  <div class="search-filters-wrapper">
    <div class="section search-filter">
      <section class="search-filter__options">
        <FilterOption
          :label="formatTimeRange(filter.time)"
          :active="isTimeFilter"
          data-filter="datetime"
          icon-class-name="fa-solid fa-calendar-days fa-lg"
          @resetButtonValue="handleButtonValue('time')"
        >
          <template #default="{ props }">
            <component
              :is="mq.desktop ? 'FilterModal' : 'FilterPopover'"
              v-if="props.isVisible"
              :is-short="true"
              :title="$t('filter.date_filter_name')"
              portal="datetime"
              class="search-filter__date"
              @close="props.close"
            >
              <FilterForm :initial-values="filter.time">
                <template #default="{ form }">
                  <TimeFilter
                    v-model="form.value"
                    @close="[handleButtonValue('time'), props.close()]"
                    @reset="[onResetFilter('time'), props.close()]"
                    @submit="[onFilter(form.value), props.close()]"
                  />
                </template>
              </FilterForm>
            </component>
          </template>
        </FilterOption>
        <FilterOption
          :label="$t('filter.label_attendees')"
          :active="!!filter.attendees"
          :count="filter.attendees !== undefined ? `${filter.attendees}` : ''"
          data-filter="attendees"
          :disabled="
            !(
              availableFilters &&
              (availableFilters.attendeesTo || availableFilters.attendeesFrom)
            )
          "
          icon-class-name="fa-solid fa-person fa-lg"
        >
          <template #default="{ props }">
            <component
              :is="mq.desktop ? 'FilterModal' : 'FilterPopover'"
              v-if="props.isVisible"
              :is-short="true"
              :class="`${mq.desktop ? '' : 'search-filter__seats'}`"
              :title="$t('filter.label_attendees')"
              portal="seats"
              @close="props.close"
            >
              <FilterForm
                class="search-filter__form"
                :initial-values="filter.attendees"
              >
                <template #default="{ form }">
                  <AttendeesFilter
                    v-model="form.value"
                    class="search-filter__attendees-input"
                    :min="availableFilters && availableFilters.attendeesFrom"
                    :max="availableFilters && availableFilters.attendeesTo"
                    @close="props.close()"
                  />
                  <FilterFooter
                    class="search-filter__footer"
                    :style="`${mq.desktop ? '' : 'left: 0'}`"
                    @cancel="props.close"
                    @reset="[onResetFilter('attendees'), props.close()]"
                    @submit="
                      [onFilter({ attendees: form.value }), props.close()]
                    "
                  />
                </template>
              </FilterForm>
            </component>
          </template>
        </FilterOption>
        <FilterOption
          v-if="mq && !mq.phone"
          :count="
            filter.price.priceFrom !== null
              ? `€ ${Number(filter.price.priceFrom).toFixed()}–${Number(
                  filter.price.priceTo
                ).toFixed()}`
              : ''
          "
          :disabled="!totalResults"
          :active="isPriceFilter"
          :label="$t('filter.label_price')"
          data-filter="price"
          icon-class-name="fa-solid fa-euro-sign fa-lg"
          @resetButtonValue="handleButtonValue('price')"
        >
          <template #default="{ props }">
            <component
              :is="mq.desktop ? 'FilterModal' : 'FilterPopover'"
              v-if="props.isVisible"
              :is-short="true"
              portal="price"
              :title="$t('filter.label_price')"
              @close="props.close"
            >
              <FilterForm :initial-values="filter">
                <template #default="{ form }">
                  <PriceFilter
                    v-model="form.value.price"
                    :histogram="priceHistogram"
                  />
                  <FilterFooter
                    class="search-filter__footer"
                    @cancel="[handleButtonValue('price'), props.close()]"
                    @reset="[onResetFilter('price'), props.close()]"
                    @submit="[onFilter(form.value.price), props.close()]"
                  />
                </template>
              </FilterForm>
            </component>
          </template>
        </FilterOption>
        <FilterOption
          v-if="mq && !mq.phone"
          :count="filter.facilities.length"
          :disabled="
            availableFilters &&
            !(availableFilters.facilities && availableFilters.facilities.length)
          "
          :label="$t('filter.label_facilities')"
          data-filter="facilities"
          icon-class-name="fa-solid fa-bell-concierge fa-lg"
        >
          <template #default="{ props }">
            <component
              :is="mq.desktop ? 'FilterModal' : 'FilterPopover'"
              v-if="props.isVisible"
              portal="services"
              :title="$t('filter.label_facilities')"
              @close="props.close"
            >
              <FilterForm
                class="search-filter__form"
                :initial-values="filter.facilities"
              >
                <template #default="{ form }">
                  <div
                    v-if="scrollShadow.top"
                    class="search-filter__form-shadow"
                  />
                  <DemandList
                    v-model="form.value"
                    class="search-filter__list"
                    type="facility"
                    :demands="facilities"
                    :column-view="mq && !mq.phone"
                    @onScroll="onScroll"
                  />
                  <FilterFooter
                    class="search-filter__footer"
                    :scroll-status="scrollShadow.bottom"
                    @cancel="props.close"
                    @reset="[onResetFilter('services'), props.close()]"
                    @submit="
                      [onFilter({ facilities: form.value }), props.close()]
                    "
                  />
                </template>
              </FilterForm>
            </component>
          </template>
        </FilterOption>
        <FilterOption
          v-if="mq && !mq.phone"
          :count="filter.features.length"
          :disabled="
            availableFilters &&
            !(availableFilters.features && availableFilters.features.length)
          "
          :label="$t('filter.label_features')"
          data-filter="features"
          icon-class-name="fa-solid fa-tree-city fa-lg"
        >
          <template #default="{ props }">
            <component
              :is="mq.desktop ? 'FilterModal' : 'FilterPopover'"
              v-if="props.isVisible"
              :title="$t('filter.label_features')"
              portal="features"
              @close="props.close()"
            >
              <FilterForm
                class="search-filter__form"
                :initial-values="filter.features"
              >
                <template #default="{ form }">
                  <DemandList
                    v-model="form.value"
                    class="search-filter__list"
                    type="feature"
                    :demands="features"
                    :column-view="mq && !mq.phone"
                  />
                  <FilterFooter
                    class="search-filter__footer"
                    :count="form.value.length"
                    @cancel="props.close"
                    @reset="[onResetFilter('features'), props.close()]"
                    @submit="
                      [onFilter({ features: form.value }), props.close()]
                    "
                  />
                </template>
              </FilterForm>
            </component>
          </template>
        </FilterOption>
        <FilterOption
          v-if="mq && mq.desktop"
          class="search-filter-direct"
          :disabled="availableFilters && !availableFilters.isDirectBooking"
          :active="filter.isDirectBooking"
          button-direct-action
          :label="$t('filter.label_direct_booking')"
          toggle
          :is-click-outside-active="false"
          data-filter="directBooking"
          icon-class-name="fa-solid fa-bolt-lightning fa-lg"
          @visibility="onFilter({ isDirectBooking: $event ? true : undefined })"
        >
          <FilterPopover class="search-filter__direct-popover">
            <section class="search-filter-only-bookings">
              <p class="search-filter-only-bookings__label">
                {{ $t('filter.direct.title') }}
              </p>
            </section>
          </FilterPopover>
        </FilterOption>
        <FilterOption
          v-if="mq && mq.desktop"
          class="search-filter-direct"
          :is-click-outside-active="false"
          :disabled="availableFilters && !availableFilters.isSocial"
          :label="$t('filter.label_social_venue')"
          :active="filter.isSocial"
          button-direct-action
          toggle
          data-filter="socialVenue"
          icon-class-name="fa-solid fa-globe fa-lg"
          @visibility="onFilter({ isSocial: $event ? true : undefined })"
        >
          <FilterPopover class="search-filter__direct-popover">
            <section class="search-filter-only-bookings">
              <p class="search-filter-only-bookings__label">
                {{ $t('filter.social.title') }}
              </p>
            </section>
          </FilterPopover>
        </FilterOption>
        <FilterOption
          v-if="mq && mq.desktop"
          class="search-filter-post-payment"
          :is-click-outside-active="false"
          :disabled="availableFilters && !availableFilters.isPostPayment"
          :label="$t('filter.label_post_payment')"
          toggle
          button-direct-action
          :active="filter.isPostPayment"
          data-filter="postPaymentBooking"
          icon-class-name="fa-solid fa-clock fa-lg"
          @visibility="onFilter({ isPostPayment: $event ? true : undefined })"
        >
          <FilterPopover class="search-filter__post-payment-popover">
            <section class="search-filter-only-bookings">
              <p class="search-filter-only-bookings__label">
                {{ $t('filter.post_payment.title') }}
              </p>
            </section>
          </FilterPopover>
        </FilterOption>
        <FilterOption
          v-if="mq && mq.desktop"
          class="search-filter-favorites"
          :is-click-outside-active="false"
          :disabled="availableFilters && !availableFilters.isFavorite"
          :label="$t('filter.label_favorite_locations')"
          :active="filter.isFavorite"
          button-direct-action
          toggle
          data-filter="favoriteLocations"
          icon-class-name="fa-solid fa-heart fa-lg"
          @visibility="
            onFilter({ hasFavoritesOnly: $event ? true : undefined })
          "
        >
          <FilterPopover class="search-filter__favorites-popover">
            <section class="search-filter-only-bookings">
              <p class="search-filter-only-bookings__label">
                {{ $t('filter.favorite_locations.title') }}
              </p>
            </section>
          </FilterPopover>
        </FilterOption>
        <FilterOption
          class="search-more-filter"
          :count="
            filter.configurations.length && mq.desktop
              ? `${filter.configurations.length}`
              : ''
          "
          :disabled="
            mq &&
            !mq.desktop &&
            (!availableFilters ||
              !(
                availableFilters.configurations &&
                availableFilters.configurations.length
              ))
          "
          :label="
            mq && mq.desktop
              ? $t('filter.label_configurations')
              : mq && !mq.phone
              ? $t('filter.label_more_mobile')
              : $t('filter.label_more')
          "
          data-filter="moreFilters"
          :icon-class-name="`${
            mq.desktop
              ? 'fa-solid fa-chair fa-lg'
              : 'fa-solid fa-ellipsis fa-lg'
          }`"
        >
          <template #default="{ props }">
            <FilterModal
              v-if="props.isVisible && mq && mq.desktop"
              portal="configurations"
            >
              <FilterForm
                class="search-filter__form"
                :initial-values="filter.configurations"
              >
                <template #default="{ form }">
                  <p
                    :class="[
                      'search-filter-more__title',
                      { 'scroll-mode': scrollShadow.top }
                    ]"
                  >
                    {{ $t('filter.label_configurations') }}
                  </p>
                  <DemandList
                    v-model="form.value"
                    class="search-filter-more__configurations"
                    size="big"
                    :demands="configurations"
                    type="configurations"
                    @onScroll="onScroll"
                  />
                  <FilterFooter
                    class="search-filter__footer"
                    @cancel="props.close"
                    @reset="[onResetFilter('configurations'), props.close()]"
                    :scroll-status="scrollShadow.bottom"
                    @submit="
                      [onFilter({ configurations: form.value }), props.close()]
                    "
                  />
                </template>
              </FilterForm>
            </FilterModal>
            <FilterPopover
              v-if="props.isVisible && mq && !mq.desktop"
              :title="$t('filter.label_more')"
              class="filter-popover__more"
              @close="props.close"
            >
              <FilterForm :initial-values="filter">
                <template #default="{ form }">
                  <div class="filter-popover__more-table">
                    <PriceFilter
                      v-if="mq && mq.phone && totalResults"
                      v-model="form.value.price"
                      :histogram="priceHistogram"
                    />
                    <ul>
                      <ListItem>
                        <template #main-content>
                          <WMCheckbox
                            v-model="form.value.isDirectBooking"
                            :disabled="
                              availableFilters &&
                              !availableFilters.isDirectBooking
                            "
                            class="search-filter__checkbox"
                          >
                            <section class="search-filter-only-bookings">
                              <p class="search-filter-only-bookings__label">
                                {{ $t('filter.direct.title') }}
                              </p>
                            </section>
                          </WMCheckbox>
                        </template>
                      </ListItem>
                      <ListItem>
                        <template #main-content>
                          <WMCheckbox
                            v-model="form.value.isSocial"
                            :disabled="
                              availableFilters && !availableFilters.isSocial
                            "
                            class="search-filter__checkbox"
                          >
                            <section class="search-filter-only-bookings">
                              <p class="search-filter-only-bookings__label">
                                {{ $t('filter.social.title') }}
                              </p>
                            </section>
                          </WMCheckbox>
                        </template>
                      </ListItem>
                      <ListItem>
                        <template #main-content>
                          <WMCheckbox
                            v-model="form.value.isPostPayment"
                            :disabled="
                              availableFilters &&
                              !availableFilters.isPostPayment
                            "
                            class="search-filter__checkbox"
                          >
                            <section class="search-filter-only-bookings">
                              <p class="search-filter-only-bookings__label">
                                {{ $t('filter.post_payment.title') }}
                              </p>
                            </section>
                          </WMCheckbox>
                        </template>
                      </ListItem>
                      <ListItem>
                        <template #main-content>
                          <WMCheckbox
                            v-model="form.value.isFavorite"
                            :disabled="
                              availableFilters && !availableFilters.isFavorite
                            "
                            class="search-filter__checkbox"
                          >
                            <section class="search-filter-only-bookings">
                              <p class="search-filter-only-bookings__label">
                                {{ $t('filter.favorite_locations.title') }}
                              </p>
                            </section>
                          </WMCheckbox>
                        </template>
                      </ListItem>
                    </ul>
                    <Accordion
                      v-if="mq && mq.phone"
                      :disabled="
                        availableFilters &&
                        !(
                          availableFilters.facilities &&
                          availableFilters.facilities.length
                        )
                      "
                    >
                      <template #header="{ collapsed, disabled }">
                        <FilterAccordionHeading
                          :title="$t('filter.label_facilities')"
                          :disabled="disabled"
                          :collapsed="collapsed"
                        />
                      </template>
                      <template #body>
                        <DemandList
                          v-model="form.value.facilities"
                          class="search-filter-mobile-accordion__body"
                          type="facility"
                          :demands="facilities"
                        />
                      </template>
                    </Accordion>
                    <Accordion
                      v-if="mq && mq.phone"
                      :disabled="
                        availableFilters &&
                        !(
                          availableFilters.features &&
                          availableFilters.features.length
                        )
                      "
                    >
                      <template #header="{ collapsed, disabled }">
                        <FilterAccordionHeading
                          :title="$t('filter.label_features')"
                          :disabled="disabled"
                          :collapsed="collapsed"
                        />
                      </template>
                      <template #body>
                        <DemandList
                          v-model="form.value.features"
                          class="search-filter-mobile-accordion__body"
                          type="feature"
                          :demands="features"
                        />
                      </template>
                    </Accordion>
                    <Accordion
                      :disabled="
                        availableFilters &&
                        !(
                          availableFilters.configurations &&
                          availableFilters.configurations.length
                        )
                      "
                    >
                      <template #header="{ collapsed, disabled }">
                        <FilterAccordionHeading
                          :title="$t('filter.label_configurations')"
                          :disabled="disabled"
                          :collapsed="collapsed"
                        />
                      </template>
                      <template #body>
                        <DemandList
                          v-model="form.value.configurations"
                          class="search-filter-mobile-accordion__body"
                          size="big"
                          type="configurations"
                          :demands="configurations"
                        />
                      </template>
                    </Accordion>
                    <ListItem v-if="form.value.organisation">
                      <template #main-content>
                        <WMCheckbox
                          :value="!!form.value.organisation"
                          class="search-filter__checkbox"
                          @input="
                            val =>
                              (form.value.organisation = val
                                ? orgName
                                : undefined)
                          "
                        >
                          <section class="search-filter-only-bookings">
                            <p class="search-filter-only-bookings__description">
                              {{ collectionName }}
                            </p>
                          </section>
                        </WMCheckbox>
                      </template>
                    </ListItem>
                  </div>
                  <div class="filter-footer-control-mobile">
                    <WMButton
                      style="margin: 20px 0"
                      small
                      color="danger"
                      data-filter="close"
                      class="button-close"
                      icon-class-name="fa-solid fa-xmark fa-sm"
                      @click="props.close()"
                    >
                      <span style="margin-left: 5px">{{
                        $t('common.close')
                      }}</span>
                    </WMButton>
                    <WMButton
                      small
                      color="primary"
                      icon-class-name="fa-solid fa-check fa-sm"
                      @click="
                        [
                          onFilter({
                            attendees: form.value.attendees,
                            categories: form.value.categories,
                            facilities: form.value.facilities,
                            features: form.value.features,
                            configurations: form.value.configurations,
                            hasFavoritesOnly: form.value.isFavorite
                              ? true
                              : undefined,
                            isDirectBooking: form.value.isDirectBooking
                              ? true
                              : undefined,
                            isSocial: form.value.isSocial ? true : undefined,
                            isPostPayment: form.value.isPostPayment
                              ? true
                              : undefined,
                            ...form.value.price,
                            ...form.value.time
                          }),
                          organisationSwitch(!!form.value.organisation),
                          props.close()
                        ]
                      "
                    >
                      <span style="margin-left: 5px">{{
                        $t('common.apply')
                      }}</span>
                    </WMButton>
                  </div>
                </template>
              </FilterForm>
            </FilterPopover>
          </template>
        </FilterOption>
        <FilterOption
          v-if="mq && mq.desktop && orgName"
          class="search-filter-direct"
          :active="!!filter.organisation"
          :label="collectionName"
          :is-click-outside-active="false"
          toggle
          @visibility="organisationSwitch"
        />
        <SearchSorting :is-on-search-page="true" />
        <WMButton
          class="search-filter__reset"
          ghost
          small
          color="danger"
          data-filter="reset"
          icon-class-name="fa-solid fa-repeat fa-sm"
          @click="reset"
        >
          <span style="margin-left: 5px">{{ $t('filter.label_reset') }}</span>
        </WMButton>
      </section>
    </div>
  </div>
</template>

<script lang="ts">
import FilterOption from '@/Search/components/FilterOption.vue';
import TimeFilter from '@/Search/components/TimeFilter.vue';
import PriceFilter from '@/Search/components/PriceFilter.vue';
import DemandList from '@/Search/components/DemandList.vue';
import FilterModal from '@/Search/components/FilterModal.vue';
import FilterForm from '@/Search/components/FilterForm.vue';
import FilterFooter from '@/Search/components/FilterFooter.vue';
import FilterPopover from '@/Search/components/FilterPopover.vue';
import AttendeesFilter from '@/Search/components/AttendeesFilter.vue';
import FilterAccordionHeading from '@/Search/components/FilterAccordionHeading.vue';
import Accordion from '@/components/Accordion.vue';
import SearchSorting from '@/Search/components/SearchSorting.vue';
import {
  useSpaceFeaturesQuery,
  useVenueFeaturesQuery,
  useVenueServicesQuery,
  useSpaceServicesQuery,
  useConfigurationsQuery,
  useSpaceCategoriesQuery,
  VenueFindResponsePriceHistogram,
  VenueFindResponseAvailableFilters,
  useGetCollectionNameQuery
} from '@/generated-types/graphql.types';
import {
  computed,
  watch,
  reactive,
  defineComponent,
  ref,
  SetupContext
} from '@vue/composition-api';
import { formatTimeRange } from '@/Search/search.utils';
import { parseObject } from '@/util/parse';
import EventBus from '@/shared/services/eventBus';
import { Portal } from 'portal-vue';
import ListItem from '@/uikit/ListItem.vue';
import { cleanObjectKeys } from '@/util/globalHelpers';
import { isEqual } from 'lodash';

const initFilters = {
  attendees: undefined,
  categories: [],
  facilities: [],
  features: [],
  configurations: [],
  isDirectBooking: undefined,
  hasFavoritesOnly: undefined,
  isSocial: undefined,
  isPostPayment: undefined,
  organisation: undefined,
  tag: undefined
};

const filterOptions = {
  time: {
    slotFrom: null,
    slotTo: null
  },
  attendees: {
    attendees: undefined
  },
  price: {
    priceFrom: null,
    priceTo: null
  },
  services: {
    facilities: []
  },
  features: {
    features: []
  },
  configurations: {
    configurations: []
  }
};

export default defineComponent({
  components: {
    ListItem,
    FilterOption,
    FilterForm,
    FilterModal,
    FilterFooter,
    FilterPopover,
    AttendeesFilter,
    TimeFilter,
    PriceFilter,
    DemandList,
    Accordion,
    FilterAccordionHeading,
    SearchSorting,
    Portal
  },
  props: {
    priceHistogram: {
      type: Object as () => VenueFindResponsePriceHistogram,
      default: null
    },
    availableFilters: {
      type: Object as () => VenueFindResponseAvailableFilters,
      default: null
    },
    totalResults: {
      type: Number,
      default: 0
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    let filter = reactive({
      categories: new Array<number>(),
      features: new Array<number>(),
      facilities: new Array<number>(),
      isDirectBooking: false,
      isFavorite: false,
      isSocial: false,
      isPostPayment: false,
      organisation: '',
      attendees: undefined,
      time: reactive({
        slotFrom: null,
        slotTo: null
      }),
      price: reactive({
        priceFrom: null,
        priceTo: null
      }),
      configurations: new Array<number>()
    });

    const orgName = ref<string>(
      Array.isArray(root.$route.query.organisation)
        ? root.$route.query.organisation.join(',')
        : root.$route.query.organisation || ''
    );

    const isTimeFilter = computed(() => {
      return Boolean(filter.time.slotFrom || filter.time.slotTo);
    });

    const isPriceFilter = computed(() => {
      return !!(filter.price.priceFrom && filter.price.priceTo);
    });

    const handleButtonValue = (filterType: 'price' | 'time'): void => {
      const queryParamFrom = filterType === 'price' ? 'priceFrom' : 'slotFrom';
      const queryParamTo = filterType === 'price' ? 'priceTo' : 'slotTo';

      if (!root.$route.query[queryParamFrom]) {
        Object.assign(filter[filterType], filterOptions[filterType]);
      } else if (
        root.$route.query[queryParamFrom] !== filter[filterType][queryParamFrom]
      ) {
        filter[filterType][queryParamFrom] = root.$route.query[queryParamFrom];
        filter[filterType][queryParamTo] = root.$route.query[queryParamTo];
      }
    };

    watch(
      () => root.$route.query,
      () => {
        if (root.$route.query) {
          Object.assign(filter, {
            ...initFilters,
            price: {
              priceTo: null,
              priceFrom: null
            },
            time: {
              slotTo: null,
              slotFrom: null
            }
          });
          Object.entries(parseObject(root.$route.query)).forEach(
            ([key, value]) => {
              if (Object.keys(filter.time).includes(key)) {
                filter.time[key] = value;
                return;
              }
              if (Object.keys(filter.price).includes(key)) {
                filter.price[key] = value;
                return;
              }
              filter[key] = value;

              if (key == 'organisation') {
                emit('organisationFilterChanged', !!value);
              }
            }
          );
        }
      },
      { immediate: true }
    );

    const onFilter = (
      values: Partial<Omit<typeof filter, 'price' | 'time'>> &
        Partial<typeof filter['price'] & typeof filter['time']>
    ): void => {
      const newQuery = {
        ...root.$route.query,
        ...values
      };

      if (!isEqual(cleanObjectKeys(newQuery), root.$route.query)) {
        globalThis.$router.replace({
          query: newQuery
        });
      }
    };

    const reset = () => {
      EventBus.$emit('filtersResetButtonClicked');
      onFilter({
        ...initFilters,
        slotFrom: undefined,
        slotTo: undefined,
        priceFrom: undefined,
        priceTo: undefined,
        sort: undefined
      });
    };

    // Why is below not a single graphql query?
    const { result: spaceFeatures } = useSpaceFeaturesQuery({
      clientId: 'legacy'
    });
    const { result: venueFeatures } = useVenueFeaturesQuery({
      clientId: 'legacy'
    });

    const { result: spaceServices } = useSpaceServicesQuery({
      clientId: 'legacy'
    });

    const { result: venueServices } = useVenueServicesQuery({
      clientId: 'legacy'
    });

    const { result: configurationsList } = useConfigurationsQuery({
      clientId: 'legacy'
    });

    const { result: activitiesList } = useSpaceCategoriesQuery({
      clientId: 'legacy'
    });

    const { result: collectionNameResponse } = useGetCollectionNameQuery(
      {
        slug: orgName.value
      },
      () => ({
        enabled: !!orgName.value
      })
    );

    // Why is the above not a single graphql query?

    const sortObjectsByBoolString = (obj1, obj2, byString, byBool) => {
      const nameOrder =
        obj1[byString] === obj2[byString]
          ? 0
          : obj1[byString] < obj2[byString]
          ? -1
          : 1;
      if ((obj1[byBool] && obj2[byBool]) || (!obj1[byBool] && !obj2[byBool])) {
        return nameOrder;
      } else if (obj1[byBool]) {
        return -1;
      } else {
        return 1;
      }
    };

    const configurations = computed(() =>
      configurationsList?.value?.getApiConfiguration
        ?.map(item => ({
          id: item?.configurationId,
          name: item?.configurationType?.toLowerCase(),
          available: props.availableFilters?.configurations?.includes(
            item?.configurationId || 0
          )
        }))
        .sort((a, b) => {
          return sortObjectsByBoolString(a, b, 'name', 'available');
        })
    );

    const activities = computed(() =>
      activitiesList?.value?.spaceCategories?.map(item => ({
        id: item?.categoryId,
        name: item?.categoryName,
        available: props.availableFilters?.categories?.includes(
          item?.categoryId || 0
        )
      }))
    );

    const features = computed(() =>
      new Array<any>()
        .concat(
          spaceFeatures?.value?.getSpaceFeatures ?? [],
          venueFeatures?.value?.getVenueFeatures ?? []
        )
        .map(item => ({
          id: item?.featureId,
          name: item?.featureName?.toLowerCase(),
          available: props.availableFilters?.features?.includes(item?.featureId)
        }))
        .sort((a, b) => {
          return sortObjectsByBoolString(a, b, 'name', 'available');
        })
    );

    const facilities = computed(() =>
      new Array<any>()
        .concat(
          spaceServices?.value?.getApiServiceSpace ?? [],
          venueServices?.value?.getApiServiceVenue ?? []
        )
        .map(item => ({
          id: item?.systemServiceId,
          name: item?.systemServiceName?.toLowerCase(),
          available: props.availableFilters?.facilities?.includes(
            item?.systemServiceId
          )
        }))
        .sort((a, b) => {
          return sortObjectsByBoolString(a, b, 'name', 'available');
        })
    );

    const organisationSwitch = (event: any): undefined => {
      if (event) {
        onFilter({
          organisation: orgName.value
        });
        emit('SearchFilters.vue organisationFilterChanged', true);
      } else {
        onFilter({
          organisation: undefined
        });
        emit('organisationFilterChanged', false);
      }
      return undefined;
    };

    const mq = computed(() => root.$mq);

    const onResetFilter = (value: string) => {
      onFilter({
        ...filterOptions[value]
      });
    };

    const scrollShadow = reactive({
      top: false,
      bottom: true
    });
    const onScroll = ({ bottom, top }) => {
      scrollShadow.bottom = bottom;
      scrollShadow.top = top;
    };

    return {
      activities,
      collectionName: computed(
        () => collectionNameResponse.value?.get_collection.collection_name
      ),
      configurations,
      facilities,
      features,
      filter,
      isPriceFilter,
      isTimeFilter,
      mq,
      orgName,
      scrollShadow,
      formatTimeRange,
      handleButtonValue,
      onFilter,
      onResetFilter,
      onScroll,
      organisationSwitch,
      reset
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.filter-popover__more {
  min-width: 280px;

  button.ghost {
    display: inline-block;
  }

  .filter-footer-control-mobile {
    display: flex;
    flex-direction: row;
    align-items: center;
    justify-content: center;
    padding: 16px 0;
    .button-close {
      margin-right: 40px !important;
    }
  }
}

.search-filters-wrapper {
  position: fixed;
  z-index: 9;
  width: 100%;
  top: 93px;
  background-color: var.$white;
  box-shadow: var.$shadow-dark-2;

  @media #{var.$small} {
    top: 103px;
  }
}
.filter-popover__more-table {
  overflow: scroll;
  @media #{var.$medium} {
    padding: 20px;
  }
}

.search-filter {
  @include mixins.flex-center-start;

  padding: 16px;
  border-bottom: var.$border-1-dark-4;
  height: fit-content;
  overflow-x: auto;
  overflow-y: hidden;

  @media #{var.$medium} {
    height: unset !important;
  }

  @media #{var.$small} {
    height: unset !important;
  }

  &,
  & * {
    box-sizing: border-box;
  }

  & &__reset {
    height: 38px;
    padding: 0 9px;

    @media #{var.$small} {
      height: 42px;
    }
  }

  &__date {
    overflow: initial !important;
    &-actions {
      display: flex;
      align-items: center;
      justify-content: space-between;

      @media #{var.$large} {
        float: right;
        justify-content: flex-end;
        & > * {
          margin-left: 10px;
        }
      }
    }
    @media #{var.$small} {
      overflow: auto !important;
    }
  }

  &__options {
    @include mixins.flex-center;
    row-gap: 15px;
    flex-shrink: 0;
  }

  &-direct &__direct-popover,
  &-post-payment &__post-payment-popover,
  &-favorites &__favorites-popover {
    visibility: hidden;
  }

  &-direct:hover &__direct-popover,
  &-post-payment:hover &__post-payment-popover,
  &-favorites:hover &__favorites-popover {
    visibility: visible;
  }

  &-direct button:disabled + div &__direct-popover,
  &-post-payment button:disabled + div &__post-payment-popover,
  &-favorites button:disabled + div &__favorites-popover {
    visibility: hidden;
  }

  &-only-bookings {
    @media #{var.$small}, #{var.$medium} {
      width: 100%;
    }
    @media #{var.$large} {
      margin: 0 -4px;
      margin-top: -12px;
      margin-bottom: -10px;

      img {
        margin-left: 10px;
      }
    }

    &__label {
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 18px;
    }

    &__description {
      @include mixins.font-16px-22lh-Regular;
      max-width: 312px;
      text-align: left;

      @media #{var.$medium} {
        width: 100%;
        word-break: break-word;
      }
    }
  }

  &__checkbox {
    padding: 6px 0 0;
  }

  &__footer {
    padding: 54px 0;

    &__date-filter {
      position: absolute;
      bottom: -60px !important;
      left: 0 !important;
    }
  }

  &__list {
    flex-grow: 1;
    overflow: auto;
    padding: 0 24px 0 50px;
  }

  &-more {
    &__title {
      position: relative;
      @include mixins.font-28px-38lh-Black;
      padding: 20px 24px 20px;
      text-align: left;
      background-color: var.$white;
      border-bottom: var.$border-1-dark-1;

      &.scroll-mode {
        box-shadow: 0 6px 24px -2px rgba(#000000, 0.2);
        transition: box-shadow 0.3s linear;
      }
    }

    &__options {
      overflow: auto;
      flex-grow: 1;
      padding: 0 40px 0;
    }

    &__configurations {
      padding: 0 20px;
    }
  }

  &__form {
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    height: calc(100% - 56px);
    @media (min-width: 1201px) {
      height: 100%;
    }

    &-shadow {
      position: relative;
      z-index: 5;
      width: 100%;
      box-shadow: 0 0 12px 5px rgba(#000000, 0.2);
      transition: box-shadow 0.3s linear;
    }
  }

  &-mobile {
    &__title {
      margin-top: 20px;
      margin-bottom: 5px;

      &--first {
        display: flex;
        justify-content: space-between;
        align-items: center;

        span {
          color: var.$dark-3;
          font-weight: normal;
          @include mixins.font-14px-20lh-Regular;
        }

        @media #{var.$medium} {
          margin-top: 0;
        }
      }
    }

    &-accordion {
      &__header {
        width: 100%;
        display: flex;
        align-items: center;
        justify-content: space-between;
      }

      &__body {
        margin-top: 10px;
      }
    }
  }

  &-option {
    @include mixins.font-14px-20lh-Medium;
    padding: 4px 9px;
    border-radius: 4px;
    border: var.$border-1-dark-4;
    margin-right: 8px;
    box-sizing: border-box;
    background-color: var.$white;
    flex-shrink: 0;

    .number-in-circle {
      background: var.$dark-1;
      margin-left: 4px;
      display: inline-block;
      line-height: 18px;
      width: 18px;
      text-align: center;
      border-radius: 50%;
      @media #{var.$small} {
        display: none;
      }
    }

    span {
      cursor: pointer;
    }

    &.highlight {
      background-color: var.$blue-1;

      span {
        color: var.$white;
      }
    }

    &.opened {
      background-color: var.$blue-1;
      box-shadow: var.$shadow-blue-1;

      span {
        color: var.$white;
      }
    }

    &.filter-modal {
      display: flex;
      justify-content: center;
    }

    &.responsive-small-hide {
      @media #{var.$small} {
        display: none;
      }
    }

    &.negative {
      color: var.$red-1;
      border-color: var.$red-3;
      position: absolute;
      right: 0;
      margin-right: 15px;
    }
  }
}
</style>
