/*eslint-disable */ // Due to a bug in eslint
<template>
  <div :class="['vue-tel-input', wrapperClasses, { disabled: disabled }]">
    <div
      v-click-outside="clickedOutside"
      :tabindex="
        dropdownOptions && dropdownOptions.tabindex
          ? dropdownOptions.tabindex
          : 0
      "
      :class="['vti__dropdown', { open: open }]"
      @keydown="keyboardNav"
      @click="toggleDropdown"
      @keydown.esc="reset"
    >
      <span class="vti__selection">
        <div
          v-if="enabledFlags"
          :class="['vti__flag', activeCountry.iso2.toLowerCase()]"
        />
        <span v-if="enabledCountryCode" class="vti__country-code">
          +{{ activeCountry.dialCode }}
        </span>
        <slot name="arrow-icon" :open="open">
          <span class="vti__dropdown-arrow">{{ open ? '▲' : '▼' }}</span>
        </slot>
      </span>
      <ul v-show="open" ref="list" class="vti__dropdown-list">
        <li
          v-for="(pb, index) in sortedCountries"
          :key="pb.iso2 + (pb.preferred ? '-preferred' : '')"
          :class="['vti__dropdown-item', getItemClass(index, pb.iso2)]"
          @click="choose(pb, true)"
          @mousemove="selectedIndex = index"
        >
          <div
            v-if="enabledFlags"
            :class="['vti__flag', pb.iso2.toLowerCase()]"
          />
          <strong>{{ pb.name }}</strong>
          <span v-if="dropdownOptions && !dropdownOptions.disabledDialCode">
            +{{ pb.dialCode }}
          </span>
        </li>
      </ul>
    </div>
    <input
      :id="inputId"
      ref="input"
      v-model="phone"
      type="tel"
      :placeholder="parsedPlaceholder"
      :disabled="disabled"
      :required="required"
      :autocomplete="autocomplete"
      :name="name"
      :class="['vti__input', inputClasses]"
      :maxlength="maxLen"
      :tabindex="
        inputOptions && inputOptions.tabindex ? inputOptions.tabindex : 0
      "
      @blur="onBlur"
      @input="onInput"
      @keyup.enter="onEnter"
      @keyup.space="onSpace"
    />
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  ref,
  computed,
  watch,
  reactive,
  onMounted,
  SetupContext
} from '@vue/composition-api';
import { parsePhoneNumber } from 'awesome-phonenumber';
import { getExample } from 'awesome-phonenumber';
import utils, {
  getCountry,
  setCaretPosition
} from '@/uikit/PhoneNumber/TelephoneField/utils';

function getDefault(key) {
  const value = utils.options[key];
  if (typeof value === 'undefined') {
    return utils.options[key];
  }
  return value;
}

// Polyfill for Event.path in IE 11: https://stackoverflow.com/a/46093727
function getParents(node, memo) {
  const parsedMemo = memo || [];
  const { parentNode } = node;

  if (!parentNode) {
    return parsedMemo;
  }

  return getParents(parentNode, parsedMemo.concat(parentNode));
}

export default defineComponent({
  name: 'VueTelInput',
  directives: {
    // Click-outside by BosNaufal: https://github.com/BosNaufal/vue-click-outside
    'click-outside': {
      bind(el, binding, vNode) {
        // Provided expression must evaluate to a function.
        if (typeof binding.value !== 'function') {
          const compName = vNode.context.name;
          let warn = `[Vue-click-outside:] provided expression ${binding.expression} is not a function, but has to be`;
          if (compName) {
            warn += `Found in component ${compName}`;
          }
          console.warn(warn);
        }
        // Define Handler and cache it on the element
        const { bubble } = binding.modifiers;
        const handler = e => {
          // Fall back to composedPath if e.path is undefined
          const path =
            e.path ||
            (e.composedPath ? e.composedPath() : false) ||
            getParents(e.target);
          if (
            bubble ||
            (path.length && !el.contains(path[0]) && el !== path[0])
          ) {
            binding.value(e);
          }
        };
        el.__vueClickOutside__ = handler;
        // add Event Listeners
        document.addEventListener('click', handler);
      },
      unbind(el) {
        // Remove Event Listeners
        document.removeEventListener('click', el.__vueClickOutside__);
        el.__vueClickOutside__ = null;
      }
    }
  },
  props: {
    value: {
      type: String,
      default: ''
    },
    placeholder: {
      type: String,
      default: () => getDefault('placeholder')
    },
    disabledFetchingCountry: {
      type: Boolean,
      default: () => getDefault('disabledFetchingCountry')
    },
    disabled: {
      type: Boolean,
      default: () => getDefault('disabled')
    },
    disabledFormatting: {
      type: Boolean,
      default: () => getDefault('disabledFormatting')
    },
    mode: {
      type: String,
      default: () => getDefault('mode')
    },
    invalidMsg: {
      type: String,
      default: () => getDefault('invalidMsg')
    },
    required: {
      type: Boolean,
      default: () => getDefault('required')
    },
    allCountries: {
      type: Array,
      default: () => getDefault('allCountries')
    },
    defaultCountry: {
      // Default country code, ie: 'AU'
      // Will override the current country of user
      type: String,
      default: () => getDefault('defaultCountry')
    },
    enabledCountryCode: {
      type: Boolean,
      default: () => getDefault('enabledCountryCode')
    },
    enabledFlags: {
      type: Boolean,
      default: () => getDefault('enabledFlags')
    },
    preferredCountries: {
      type: Array,
      default: () => getDefault('preferredCountries')
    },
    onlyCountries: {
      type: Array,
      default: () => getDefault('onlyCountries')
    },
    ignoredCountries: {
      type: Array,
      default: () => getDefault('ignoredCountries')
    },
    autocomplete: {
      type: String,
      default: () => getDefault('autocomplete')
    },
    autofocus: {
      type: Boolean,
      default: () => getDefault('autofocus')
    },
    name: {
      type: String,
      default: () => getDefault('name')
    },
    wrapperClasses: {
      type: [String, Array, Object],
      default: () => getDefault('wrapperClasses')
    },
    inputClasses: {
      type: [String, Array, Object],
      default: () => getDefault('inputClasses')
    },
    inputId: {
      type: String,
      default: () => getDefault('inputId')
    },
    dropdownOptions: {
      type: Object,
      default: () => getDefault('dropdownOptions')
    },
    inputOptions: {
      type: Object,
      default: () => getDefault('inputOptions')
    },
    maxLen: {
      type: Number,
      default: () => getDefault('maxLen')
    },
    validCharactersOnly: {
      type: Boolean,
      default: () => getDefault('validCharactersOnly')
    },
    dynamicPlaceholder: {
      type: Boolean,
      default: () => getDefault('dynamicPlaceholder')
    }
  },
  setup(props: any, context: SetupContext) {
    const { root, emit } = context;
    const finishMounted = ref<boolean>(false);
    const activeCountry = reactive({ iso2: '', dialCode: '' });
    const phone = ref<string>('');
    const selectedIndex = ref(null);
    const open = ref<boolean>(false);
    const cursorPosition = ref<number>(0);
    const typeToFindInput = ref<string>('');
    const typeToFindTimer = ref(null);
    const input = ref(null);
    const list = ref(null);

    const parsedPlaceholder = computed(() => {
      if (!finishMounted.value) {
        return '';
      }
      if (props.dynamicPlaceholder) {
        const mode = props.mode || 'international';
        return getExample(activeCountry.iso2, 'mobile').getNumber(mode);
      }
      return props.placeholder;
    });

    const parsedMode = computed(() => {
      if (props.mode) {
        if (!['international', 'national'].includes(props.mode)) {
          console.error('Invalid value of prop "mode"');
        } else {
          return props.mode;
        }
      }
      if (!phone.value || phone.value[0] !== '+') {
        return 'national';
      }
      return 'international';
    });

    /**
     * Get the list of countries from the list of iso2 code
     */
    const getCountries = (list = []) => {
      return list
        .map(countryCode => this.findCountry(countryCode))
        .filter(Boolean);
    };

    const filteredCountries = computed(() => {
      // List countries after filtered
      if (props.onlyCountries.length) {
        return getCountries(props.onlyCountries);
      }

      if (props.ignoredCountries.length) {
        return props.allCountries.filter(
          ({ iso2 }) =>
            !props.ignoredCountries.includes(iso2.toUpperCase()) &&
            !props.ignoredCountries.includes(iso2.toLowerCase())
        );
      }

      return props.allCountries;
    });

    const sortedCountries = computed(() => {
      // Sort the list countries: from preferred countries to all countries
      const _preferredCountries = getCountries(props.preferredCountries).map(
        country => ({ ...country, preferred: true })
      );

      return [..._preferredCountries, ...filteredCountries.value];
    });

    const phoneObject = computed(() => {
      const result = parsePhoneNumber(phone.value, {
        regionCode: activeCountry.iso2
      });
      Object.assign(result, {
        isValid: result.valid,
        country: activeCountry
      });
      return result;
    });

    const phoneText = computed(() => {
      let key = 'input';
      if (phoneObject.value.valid) {
        key = parsedMode.value;
      }
      return phoneObject.value.number[key] || '';
    });

    const findCountry = (iso: string = '') => {
      return props.allCountries.find(
        country => country.iso2 === iso.toUpperCase()
      );
    };

    const getItemClass = (index, iso2) => {
      const highlighted = selectedIndex.value === index;
      const lastPreferred = index === props.preferredCountries.length - 1;
      const preferred = props.preferredCountries.some(
        c => c.toUpperCase() === iso2
      );
      return {
        highlighted,
        'last-preferred': lastPreferred,
        preferred
      };
    };

    const testCharacters = (): boolean => {
      const re = /^[()\-+0-9\s]*$/;
      return re.test(phone.value);
    };

    const onBlur = (): void => {
      emit('blur');
      emit('onBlur'); // Deprecated
    };

    const onEnter = (): void => {
      emit('enter');
      emit('onEnter'); // Deprecated
    };

    const onSpace = (): void => {
      emit('space');
      emit('onSpace'); // Deprecated
    };

    const toggleDropdown = (): void => {
      if (props.disabled) {
        return;
      }
      open.value = !open.value;
    };

    const clickedOutside = (): void => {
      open.value = false;
    };

    const reset = (): void => {
      selectedIndex.value = sortedCountries.value
        .map(c => c.iso2)
        .indexOf(activeCountry.iso2);
      open.value = false;
    };

    const onInput = (e): void => {
      // Get the current value of the input
      let value = e.target.value;

      // Replace any non-digit or nonplus sign characters with an empty string
      value = value.replace(/[^0-9+]/g, '');

      // Update the input value with the cleaned up value
      e.target.value = value;
      phone.value = value;

      if (props.validCharactersOnly && !testCharacters()) {
        return;
      }

      input.value.setCustomValidity(
        phoneObject.value.valid ? '' : props.invalidMsg
      );
      // Returns response.number to assign it to v-model (if being used)
      // Returns full response for cases @input is used
      // and parent wants to return the whole response.
      emit('input', phoneText.value, phoneObject.value);
      emit('onInput', phoneObject.value); // Deprecated

      // Keep the current cursor position just in case the input reformatted,
      // and it gets moved to the last character.
      if (e && e.target) {
        cursorPosition.value = e.target.selectionStart;
      }
    };

    const choose = (country, toEmitInputEvent = false) => {
      let parsedCountry = country;
      if (typeof parsedCountry === 'string') {
        parsedCountry = findCountry(parsedCountry);
      }
      if (!parsedCountry) {
        return;
      }
      Object.assign(activeCountry, parsedCountry || activeCountry || {});
      if (
        phone.value &&
        phone.value[0] === '+' &&
        activeCountry.iso2 &&
        phoneObject.value.number.national
      ) {
        // Attach the current phone number with the newly selected country
        phone.value = parsePhoneNumber(phoneObject.value.number.national, {
          regionCode: activeCountry.iso2
        }).number?.international.replace(/\s/g, '');
      } else if (
        props.inputOptions &&
        props.inputOptions.showDialCode &&
        parsedCountry
      ) {
        // Reset phone if the showDialCode is set
        phone.value = `+${parsedCountry.dialCode}`;
      }
      if (toEmitInputEvent) {
        emit('input', phoneText.value, phoneObject.value);
        emit('onInput', phoneObject.value); // Deprecated
      }
    };

    const initializeCountry = () => {
      return new Promise(resolve => {
        /**
         * 1. If the phone included prefix (+12), try to get the country and set it
         */
        if (phone.value && phone.value[0] === '+') {
          const _activeCountry = parsePhoneNumber(phone.value).regionCode;
          if (_activeCountry) {
            choose(_activeCountry);
            resolve();
            return;
          }
        }
        /**
         * 2. Use default country if passed from parent
         */
        if (props.defaultCountry) {
          const _defaultCountry = findCountry(props.defaultCountry);
          if (_defaultCountry) {
            choose(_defaultCountry);
            resolve();
            return;
          }
        }
        const fallbackCountry =
          findCountry(props.preferredCountries[0]) ||
          filteredCountries.value[0];
        /**
         * 3. Check if fetching country based on user's IP is allowed, set it as the default country
         */
        if (!props.disabledFetchingCountry) {
          getCountry()
            .then(res => {
              Object.assign(activeCountry, findCountry(res) || activeCountry);
            })
            .catch(error => {
              console.warn(error);
              /**
               * 4. Use the first country from preferred list (if available) or all countries list
               */
              choose(fallbackCountry);
            })
            .finally(() => {
              resolve();
            });
        } else {
          /**
           * 4. Use the first country from preferred list (if available) or all countries list
           */
          choose(fallbackCountry);
          resolve();
        }
      });
    };

    const keyboardNav = e => {
      if (e.keyCode === 40) {
        // down arrow
        e.preventDefault();
        open.value = true;
        if (!selectedIndex.value) {
          selectedIndex.value = 0;
        } else {
          selectedIndex.value = Math.min(
            sortedCountries.value.length - 1,
            selectedIndex.value + 1
          );
        }
        const selEle = list.value.children[selectedIndex.value];
        if (
          selEle.offsetTop + selEle.clientHeight >
          list.value.scrollTop + list.value.clientHeight
        ) {
          list.value.scrollTop =
            selEle.offsetTop - list.value.clientHeight + selEle.clientHeight;
        }
      } else if (e.keyCode === 38) {
        // up arrow
        e.preventDefault();
        open.value = true;
        if (!selectedIndex.value) {
          selectedIndex.value = sortedCountries.value.length - 1;
        } else {
          selectedIndex.value = Math.max(0, selectedIndex.value - 1);
        }
        const selEle = list.value.children[selectedIndex.value];
        if (selEle.offsetTop < list.value.scrollTop) {
          list.value.scrollTop = selEle.offsetTop;
        }
      } else if (e.keyCode === 13) {
        // enter key
        if (!selectedIndex.value) {
          choose(sortedCountries.value[selectedIndex.value]);
        }
        open.value = !open.value;
      } else {
        // typing a country's name
        typeToFindInput.value += e.key;
        clearTimeout(typeToFindTimer.value);
        typeToFindTimer.value = setTimeout(() => {
          typeToFindInput.value = '';
        }, 700);
        // don't include preferred countries so we jump to the right place in the alphabet
        const typedCountryI = sortedCountries.value
          .slice(props.preferredCountries.length)
          .findIndex(c =>
            c.name.toLowerCase().startsWith(typeToFindInput.value)
          );
        if (typedCountryI >= 0) {
          selectedIndex.value = props.preferredCountries.length + typedCountryI;
          const selEle = list.value.children[selectedIndex.value];
          const needToScrollTop = selEle.offsetTop < list.value.scrollTop;
          const needToScrollBottom =
            selEle.offsetTop + selEle.clientHeight >
            list.value.scrollTop + list.value.clientHeight;
          if (needToScrollTop || needToScrollBottom) {
            list.value.scrollTop =
              selEle.offsetTop - list.value.clientHeight / 2;
          }
        }
      }
    };

    watch(
      () => props.value,
      () => {
        if (props.value) {
          phone.value = props.value.trim();
        }
      },
      { immediate: true }
    );

    watch(
      () => open.value,
      () => {
        emit(open.value ? 'open' : 'close');
      },
      { immediate: true }
    );

    watch(
      () => activeCountry,
      () => {
        if (activeCountry && activeCountry.iso2) {
          emit('country-changed', activeCountry);
        }
      },
      { immediate: true }
    );

    watch(
      () => phone.value,
      (newValue, oldValue) => {
        if (props.validCharactersOnly && !testCharacters()) {
          root.$nextTick(() => {
            phone.value = oldValue;
          });
        } else if (newValue) {
          if (newValue[0] === '+') {
            const code = parsePhoneNumber(newValue).regionCode;
            if (code) {
              Object.assign(activeCountry, findCountry(code) || activeCountry);
            }
          }
        }
        // Reset the cursor to current position if it's not the last character.
        if (oldValue && cursorPosition.value < oldValue.length) {
          root.$nextTick(() => {
            setCaretPosition(input.value, cursorPosition.value);
          });
        }
      },
      { immediate: true }
    );

    watch(
      () => phoneObject.value.valid,
      _value => {
        if (_value) {
          phone.value = phoneText.value.replace(/\s/g, '');
        }
        emit('validate', phoneObject.value);
        emit('onValidate', phoneObject.value); // Deprecated
      },
      { immediate: true }
    );

    onMounted(() => {
      if (props.autofocus) {
        input.value.focus();
      }
      initializeCountry()
        .then(() => {
          if (
            !phone.value &&
            props.inputOptions &&
            props.inputOptions.showDialCode &&
            activeCountry.dialCode
          ) {
            phone.value = `+${activeCountry.dialCode}`;
          }
          emit('validate', phoneObject.value);
          emit('onValidate', phoneObject.value); // Deprecated
        })
        .catch(console.error)
        .finally(() => {
          finishMounted.value = true;
        });
    });

    return {
      activeCountry,
      open,
      input,
      list,
      parsedPlaceholder,
      phone,
      sortedCountries,
      choose,
      clickedOutside,
      getItemClass,
      keyboardNav,
      onBlur,
      onEnter,
      onInput,
      onSpace,
      reset,
      toggleDropdown
    };
  }
});
</script>

<style src="./TelephoneField/sprite.css"></style>
<style>
.vue-tel-input {
  border-radius: 3px;
  display: flex;
  border: 1px solid #bbb;
  text-align: left;
}
.vue-tel-input.disabled .selection,
.vue-tel-input.disabled .dropdown,
.vue-tel-input.disabled input {
  cursor: no-drop;
}
.vue-tel-input:focus-within {
  box-shadow: inset 0 1px 1px rgba(0, 0, 0, 0.075),
    0 0 8px rgba(102, 175, 233, 0.6);
  border-color: #66afe9;
}
.vti__dropdown {
  display: flex;
  flex-direction: column;
  align-content: center;
  justify-content: center;
  position: relative;
  padding: 7px;
  cursor: pointer;
}
.vti__dropdown.show {
  max-height: 300px;
  overflow: scroll;
}
.vti__dropdown.open {
  background-color: #f3f3f3;
}
.vti__dropdown:hover {
  background-color: #f3f3f3;
}
.vti__selection {
  font-size: 0.8em;
  display: flex;
  align-items: center;
}
.vti__selection .vti__country-code {
  color: #666;
}
.vti__flag {
  margin-right: 5px;
  margin-left: 5px;
}
.vti__dropdown-list {
  z-index: 1;
  padding: 0;
  margin: 0;
  text-align: left;
  list-style: none;
  max-height: 200px;
  overflow-y: scroll;
  position: absolute;
  top: 33px;
  left: -1px;
  background-color: #fff;
  border: 1px solid #ccc;
  width: 390px;
}
.vti__dropdown-arrow {
  transform: scaleY(0.5);
  display: inline-block;
  color: #666;
}
.vti__dropdown-item {
  cursor: pointer;
  padding: 4px 15px;
}
.vti__dropdown-item.highlighted {
  background-color: #f3f3f3;
}
.vti__dropdown-item.last-preferred {
  border-bottom: 1px solid #cacaca;
}
.vti__dropdown-item .vti__flag {
  display: inline-block;
  margin-right: 5px;
}
.vti__input {
  border: none;
  border-radius: 0 2px 2px 0;
  width: 100%;
  outline: none;
  padding-left: 7px;
}
</style>
/*eslint-enable */
