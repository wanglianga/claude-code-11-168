export type Role = "HOST" | "PARTICIPANT";
export type MemberStatus = "WAITING" | "ADMITTED" | "REMOVED";

export interface MeetingInfo {
  id: string;
  title: string;
  inviteCode: string;
  hostId: string;
  ip: string;
  ended: boolean;
  hostConnected: boolean;
  createdAt: number;
}

export interface Member {
  id: string;
  name: string;
  role: Role;
  status: MemberStatus;
  online: boolean;
  joinedAt: number;
  admitted: boolean;
}

export interface DeckSummary {
  id: string;
  title: string;
  status: "ACTIVE" | "CANDIDATE";
  pageCount: number;
  fromTransport: boolean;
  source: string;
  createdAt: number;
  activatedAt: number | null;
}

export interface PageMeta {
  page: number;
  kind: "SVG" | "IMAGE";
  mime: string;
  width: number;
  height: number;
  title: string;
  text: string;
  size: number;
  sha: string;
}

export interface DeckMeta {
  deckId: string;
  title: string;
  status: "ACTIVE" | "CANDIDATE";
  fromTransport: boolean;
  source: string;
  pageCount: number;
  width: number;
  height: number;
  byteSize: number;
  pages: PageMeta[];
}

export interface Pointer {
  deckId: string;
  page: number;
  x: number;
  y: number;
}

export interface ShareState {
  deckId: string | null;
  page: number;
  rev: number;
  pointer: Pointer | null;
  controlKind: "HOST" | "DELEGATED";
  controllerId: string | null;
  hostConnected: boolean;
  controlAlert: boolean;
  handover: { fromUserId: string; toUserId: string } | null;
}

export interface TransferState {
  mode: "FOLLOW" | "SELF";
  loadedPages: number[];
  queue: number[];
  ready: boolean;
  cancelled: boolean;
  pausedUntil: number;
  strategy: string;
}

export interface PrepParams {
  strategy: string;
  windowOffsets: number[];
  pageSize: number;
  pageCount: number;
  throughputBps: number;
  perPageSeconds: number;
  fullDeckBytes: number;
  fullDeckSeconds: number;
  nearWindowBytes: number;
  nearWindowSeconds: number;
  startPage: number;
  jumpPage: number;
  jumpAtSeconds: number;
  joinWindowPages: number[];
  jumpWindowPages: number[];
}

export interface Snapshot {
  meeting: MeetingInfo;
  members: Member[];
  decks: DeckSummary[];
  share: ShareState;
  transfers: Record<string, Record<string, TransferState>>;
  prep: PrepParams;
  serverTime: number;
  me: { id: string; name: string; role: Role; status: MemberStatus };
  inviteCode: string;
}

export interface Marker {
  id: string;
  deckId: string;
  page: number;
  note: string;
  createdAt: number;
}
