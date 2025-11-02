<script lang="ts">
import { defineComponent, SetupContext, reactive } from '@vue/composition-api';
import {
  GetCustomerTokensQuery,
  GetCustomerTokensQueryVariables,
  useGetCustomerTokensQuery,
  Account
} from '@/generated-types/graphql.types';
import { ApolloQueryResult } from 'apollo-client/core/types';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';

export default defineComponent({
  props: {
    id: {
      type: Number,
      default: null
    }
  },
  setup(props, context: SetupContext) {
    const { emit } = context;

    const queryVariables = reactive<GetCustomerTokensQueryVariables>({
      accountId: props.id
    });
    const {
      onResult
    }: UseQueryReturn<GetCustomerTokensQuery, GetCustomerTokensQueryVariables> =
      useGetCustomerTokensQuery(queryVariables);

    onResult((result: ApolloQueryResult<GetCustomerTokensQuery>) => {
      const customerTokens: Account = result.data?.get_customer_tokens;

      // WM-2769; bug causing saved storage data to confuse our admin users in thinking the vendor data is incorrect
      localStorage.clear();

      globalThis.$store?.dispatch('authentication/authorize', {
        accessToken: customerTokens.access_token,
        refreshToken: customerTokens.refresh_token
      });

      emit('authorized');
    });

    return {};
  }
});
</script>
