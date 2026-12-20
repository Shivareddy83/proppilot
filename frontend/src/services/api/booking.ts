import type {Booking} from '../../types';
export const bookingApi={availability:async()=>({slots:['10:00','11:30','14:00','16:30']}),create:async(data:Booking)=>({id:`demo-${Date.now()}`,status:'received',...data})};
