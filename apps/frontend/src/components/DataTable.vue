<template>
  <table :class="css.table">
    <thead :class="css.thead" :style="theadStyle">
      <tr :class="css.theadTr">
        <th
          v-for="(item, columnIndex) in headers"
          :key="item.label.toUpperCase()"
          :class="
            headerItemClass(item, [css.theadTh, `header-column-${columnIndex}`])
          "
          :style="getColumnWidth(item)"
        >
          <!-- header text -->
          <div
            v-if="!isFieldSpecial(item.name) && !item.customHeader"
            :class="[css.thWrapper, `header-column-${columnIndex}`]"
            @click="orderBy(item.name)"
          >
            {{ item.label.toUpperCase() }}
            <div
              v-if="item.sortable"
              :class="arrowsWrapper(item.name, css.arrowsWrapper)"
            >
              <div v-if="showOrderArrow(item, 'desc')" :class="css.arrowUp" />
              <div v-if="showOrderArrow(item, 'asc')" :class="css.arrowDown" />
            </div>
          </div>
          <!-- end header text -->
        </th>
      </tr>
    </thead>
    <tbody :class="css.tbody" :style="tbodyStyle">
      <!-- spinner slot -->
      <template v-if="isLoading">
        <tr :class="css.tbodyTrSpinner">
          <td :colspan="headers.length" :class="css.tbodyTdSpinner">
            <slot name="spinner" />
          </td>
        </tr>
      </template>
      <!-- end spinner slot -->
      <!-- table rows -->
      <template v-else-if="data.length">
        <tr
          v-for="(item, index) in data"
          :key="index"
          :class="[css.tbodyTr, `row-${index}`]"
        >
          <td
            v-for="(key, columnIndex) in headers"
            :key="`${index}-${key.name}`"
            :class="[css.tbodyTd, `column-${columnIndex}`]"
            :style="getColumnWidth(key)"
            style="display: table-cell; vertical-align: middle"
          >
            <slot
              v-if="key.customElement"
              :row-data="item"
              :row-index="index"
              :name="customElementName(key)"
            />
            <template v-else-if="key.format">{{
              key.format(item[key.name])
            }}</template>
            <template v-else>{{ item[key.name] }}</template>
          </td>
        </tr>
      </template>
      <!-- end table rows -->
      <!-- table not found row -->
      <template v-else>
        <tr :class="css.notFoundTr">
          <td :colspan="headers.length" :class="css.notFoundTd">
            {{ notFoundMessage }}
          </td>
        </tr>
      </template>
      <!-- end table not found row -->
    </tbody>
    <tfoot v-if="hasSlots" :class="css.tfoot">
      <tr :class="css.tfootTr">
        <th :colspan="headers.length" :class="css.tfootTd">
          <div :class="css.footer">
            <slot name="ItemsPerPage" />
            <slot name="pagination" />
          </div>
        </th>
      </tr>
    </tfoot>
  </table>
</template>

<script lang="ts">
import { defineComponent, ref, computed, PropType } from '@vue/composition-api';
import VueI18n from 'vue-i18n';
import TranslateResult = VueI18n.TranslateResult;
import { Undefined } from '@/typings/global';
import { Translation } from '@/typings/general';

type HeaderField = {
  name: string;
  label: TranslateResult;
  sortable: boolean;
  customElement: string;
};
type columnWidthType = {
  width: string;
};

export default defineComponent({
  name: 'DataTable',
  props: {
    headerFields: {
      type: Array as () => HeaderField[],
      required: true
    },
    data: {
      type: Array,
      required: true
    },
    isLoading: {
      type: Boolean,
      default: false
    },
    sortField: {
      type: String,
      default: ''
    },
    sort: {
      type: String,
      default: ''
    },
    notFoundMsg: {
      type: [String, Object] as PropType<Translation>,
      default: ''
    },
    trackBy: {
      type: String,
      default: 'id'
    },
    css: {
      type: Object,
      default: () => ({
        table: '',
        thead: 'thead',
        theadTr: 'thead-tr',
        theadTh: 'thead-th',
        tbody: 'tbody',
        tbodyTr: 'tbody-tr',
        tbodyTrSpinner: 'tbody-tr-spinner',
        tbodyTd: 'tbody-td',
        tbodyTdSpinner: 'tbody-td-spinner',
        tfoot: 'tfoot',
        tfootTd: 'tfoot-td',
        tfootTr: 'tfoot-tr',
        footer: 'footer',
        thWrapper: 'th-wrapper',
        thWrapperCheckboxes: 'th-wrapper-checkboxes',
        arrowsWrapper: 'arrows-wrapper',
        arrowUp: 'arrow-up',
        arrowDown: 'arrow-down',
        checkboxHeader: 'checkbox-header',
        checkbox: 'checkbox',
        notFoundTr: 'not-found-tr',
        notFoundTd: 'not-found-td'
      })
    },
    tableHeight: {
      type: String,
      default: ''
    },
    defaultColumnWidth: {
      type: String,
      default: '150px'
    },
    onlyShowOrderedArrow: {
      type: Boolean,
      default: false
    }
  },
  setup(props, context) {
    const sortedField = ref<string>(props.sortField);
    const sortedDir = ref<string>(props.sort);
    const notFoundMessage = ref<string>(props.notFoundMsg);
    const loading = ref<boolean>(props.isLoading);

    const tbodyStyle = computed(() => {
      if (props.tableHeight) {
        return {
          height: props.tableHeight,
          display: 'block',
          overflowX: 'auto'
        };
      }
      return null;
    });

    const theadStyle = computed(() =>
      props.tableHeight ? { display: 'block' } : null
    );

    const headers = computed(() => {
      if (
        props.headerFields &&
        props.headerFields.constructor === Array &&
        props.headerFields.length
      ) {
        return Object.keys(props.headerFields).map(key => {
          const field = props.headerFields[key];
          if (typeof field === 'string') {
            return { label: field, name: field };
          }
          return field;
        });
      }
      return [];
    });

    const arrowsWrapper = (field, className): string => {
      if (sortedField.value === field && sortedDir.value) {
        return `${className} centralized`;
      }
      return className;
    };

    const updateData = (): void => {
      const params = {
        sortField: sortedField.value,
        sort: sortedDir.value
      };

      context.emit('on-update', params);
    };

    const isFieldSortable = (field): Undefined<boolean> => {
      const foundHeader = props.headerFields.find(item => item.name === field);
      return foundHeader && foundHeader.sortable;
    };

    const orderBy = (field): void => {
      if (isFieldSortable(field)) {
        if (sortedField.value === field) {
          sortedDir.value = sortedDir.value === 'asc' ? 'desc' : 'asc';
        } else {
          sortedDir.value = 'desc';
          sortedField.value = field;
        }
        updateData();
      }
    };

    const headerItemClass = (item, className = []): string => {
      const classes = className.join(' ');
      return item && item.sortable ? classes : `${classes} no-sortable`;
    };

    const isFieldSpecial = (field): boolean => field.indexOf('__') > -1;

    const getColumnWidth = (item): Undefined<columnWidthType> => {
      if (props.tableHeight) {
        if (item.name === '__slot:checkboxes') {
          return { width: '50px' };
        }
        return { width: item.width || props.defaultColumnWidth };
      }
    };

    const customElementName = ({ customElement, name }): string =>
      typeof customElement === 'string' ? customElement : name;

    const showOrderArrow = (item, sortDir): boolean => {
      if (props.onlyShowOrderedArrow) {
        return sortedField.value === item.name && sortedDir.value !== sortDir;
      }
      return (
        sortedField.value !== item.name ||
        (sortedField.value === item.name && sortedDir.value === sortDir)
      );
    };

    const hasSlots = computed(() => {
      return (
        context.slots.pagination !== undefined ||
        context.slots.ItemsPerPage !== undefined
      );
    });

    return {
      hasSlots,
      headers,
      loading,
      notFoundMessage,
      sortedField,
      sortedDir,
      tbodyStyle,
      theadStyle,
      arrowsWrapper,
      customElementName,
      getColumnWidth,
      headerItemClass,
      isFieldSpecial,
      orderBy,
      showOrderArrow,
      updateData
    };
  }
});
</script>
