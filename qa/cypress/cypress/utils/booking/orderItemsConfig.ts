type OrderItemType = {
  reference_id: number
  order_item_type: string
  quantity: number
}

export const defaultOrderItems: OrderItemType[] = [
  {
    reference_id: 1,
    order_item_type: 'SPACE',
    quantity: 1,
  },
  {
    reference_id: 1,
    order_item_type: 'CONFIGURATION',
    quantity: 1,
  },
]

export const manualBookingOrderItems: OrderItemType[] = [
  {
    reference_id: 2,
    order_item_type: 'SPACE',
    quantity: 1,
  },
  {
    reference_id: 5,
    order_item_type: 'CONFIGURATION',
    quantity: 1,
  },
]
