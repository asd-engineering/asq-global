<template>
  <div />
</template>
<script lang="ts">
import { defineComponent, SetupContext, reactive } from '@vue/composition-api';
import {
  usePhoneValidityQuery,
  PhoneValidityQuery,
  PhoneValidityQueryVariables
} from '@/generated-types/graphql.types';
import { ApolloQueryResult } from 'apollo-client/core/types';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';

export default defineComponent({
  props: {
    phone: {
      type: Object,
      default: () => {}
    }
  },
  setup(props: any, context: SetupContext) {
    const { emit } = context;

    const queryVariables = reactive<PhoneValidityQueryVariables>({
      input: props.phone
    });
    const {
      onResult
    }: UseQueryReturn<PhoneValidityQuery, PhoneValidityQueryVariables> =
      usePhoneValidityQuery(queryVariables);

    onResult((result: ApolloQueryResult<PhoneValidityQuery>) => {
      const isPhoneValid = result.data?.phone_validity.is_valid;
      emit('validated', isPhoneValid);
    });

    return {};
  }
});
</script>
