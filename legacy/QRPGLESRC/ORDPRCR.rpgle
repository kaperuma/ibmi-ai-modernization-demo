**FREE
// ===================================================================
// ORDPRCR - Order pricing, credit check, routing and ship date
//
// SYNTHETIC DEMO PROGRAM. Written for a public portfolio project;
// it is not taken from any employer or client system.
//
// Called by order entry with one order line. Returns status,
// net value, fulfilment warehouse and promised ship date.
// ===================================================================
ctl-opt dftactgrp(*no) actgrp(*caller) datfmt(*iso) timfmt(*iso);

dcl-f CUSMAS keyed usage(*input);

dcl-pi ORDPRCR;
  pCust      char(5)       const;
  pPrice     packed(7:3)   const;
  pQty       packed(7:0)   const;
  pPrio      char(1)       const;
  pOrdDate   date          const;
  pOrdTime   time          const;
  pStatus    char(1);
  pReason    char(20);
  pNet       packed(11:2);
  pWhse      char(2);
  pShipDate  date;
end-pi;

dcl-s gross    packed(13:3);
dcl-s discPct  packed(3:2);
dcl-s dayIdx   int(10);

// ---- initialise outputs -------------------------------------------
pStatus   = 'A';
pReason   = *blanks;
pNet      = 0;
pWhse     = *blanks;
pShipDate = *loval;

// ---- customer lookup ----------------------------------------------
chain pCust CUSMAS;
if not %found(CUSMAS);
  pStatus = 'R';
  pReason = 'CUSTOMER_NOT_FOUND';
  *inlr = *on;
  return;
endif;

// ---- volume discount ----------------------------------------------
select;
  when pQty >= 500;
    discPct = 0.08;
  when pQty >= 100;
    discPct = 0.05;
  other;
    discPct = 0;
endsl;

gross = pQty * pPrice;
eval(h) pNet = gross * (1 - discPct);

// ---- credit check -------------------------------------------------
if CMHOLD = 'H';
  pStatus = 'H';
  pReason = 'CUST_HOLD';
elseif CMBAL + pNet > CMCRLM;
  pStatus = 'H';
  pReason = 'CREDIT_LIMIT';
endif;

// ---- warehouse routing --------------------------------------------
if pPrio = 'R';
  pWhse = 'P2';
else;
  pWhse = CMWHSE;
endif;

// ---- promised ship date -------------------------------------------
pShipDate = pOrdDate;
if pOrdTime > t'14.00.00';
  pShipDate += %days(1);
endif;

// 2001-01-01 was a Monday: index 0=Mon ... 5=Sat, 6=Sun
dayIdx = %rem(%diff(pShipDate : d'2001-01-01' : *days) : 7);
dow dayIdx >= 5;
  pShipDate += %days(1);
  dayIdx = %rem(%diff(pShipDate : d'2001-01-01' : *days) : 7);
enddo;

*inlr = *on;
return;
