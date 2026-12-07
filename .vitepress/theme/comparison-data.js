// Editorial shape templates only. No SKU, listing verification or performance data.
export const comparisonCases = [
  {
    id: 'carry',
    label: 'Everyday carry',
    question: 'How do you want to carry your day?',
    description: 'Compare carrying positions and access habits, not claimed capacity. These are generic bag shapes, not tested products.',
    priorities: [
      { id: 'hands-free', label: 'Hands free', order: ['backpack', 'crossbody', 'tote'], rule: 'Start with a backpack for a two-strap carrying layout. If back carry is excluded, a crossbody is the hands-free alternative; a handheld tote is a different trade-off.' },
      { id: 'reach', label: 'Reach without removing', order: ['crossbody', 'tote', 'backpack'], rule: 'Start with a crossbody for a bag worn at your side. A handheld tote is an alternative for access while carried; a backpack asks for a different access routine.' },
      { id: 'handheld', label: 'Prefer handheld', order: ['tote', 'crossbody', 'backpack'], rule: 'Start with the handheld tote when carrying by the handles is intentional. Crossbody and backpack shapes remain alternatives if hands-free carry matters more later.' },
    ],
    constraints: [
      { id: 'no-back-carry', label: 'No back carry', kind: 'form', excludes: ['backpack'], note: 'Excludes the backpack template because it is defined here as back-carried.', reason: 'Its back-carried form conflicts with “No back carry”.' },
      { id: 'confirmed-laptop-fit', label: 'Confirmed laptop fit', kind: 'evidence', note: 'Requires current listing evidence for your exact device. None of these templates has that evidence.', reason: 'Unknown: laptop fit is not verified for any live listing. A bag shape cannot confirm that your device fits.' },
    ],
    options: [
      {
        id: 'backpack', title: 'Backpack', category: 'bags', categoryLabel: 'bags', form: 'Two straps · back-carried',
        description: 'A two-strap bag shape for carrying behind you. This describes its layout, not comfort, capacity or load support.',
        reasons: { 'hands-free': 'The two-strap layout leaves your hands available; actual comfort and fit still need checking.', reach: 'An alternative if back carry matters more than reaching the opening while it stays in place.', handheld: 'An alternative only if you decide that back carry matters more than carrying by the handles.' },
        check: 'Check strap adjustment, opening layout, listed dimensions and the fit of each essential item.',
        avoid: 'Do not choose this direction if you need to avoid back carry or want frequent access without repositioning the bag.',
      },
      {
        id: 'crossbody', title: 'Crossbody', category: 'bags', categoryLabel: 'bags', form: 'Single strap · side-carried',
        description: 'A single-strap shape worn across the body. Access and strap position depend on the specific design and how you wear it.',
        reasons: { 'hands-free': 'A hands-free alternative without the backpack layout; the single strap is a different carrying arrangement.', reach: 'The side-carried layout is the editor’s starting direction for reaching a bag without taking it off.', handheld: 'An alternative if you want to move from handle carry to a strap worn across the body.' },
        check: 'Check the strap range, closure access and listed dimensions against what you actually carry.',
        avoid: 'Do not choose this direction if a single cross-body strap is unwelcome or your essentials do not fit the verified dimensions.',
      },
      {
        id: 'tote', title: 'Handheld tote', category: 'bags', categoryLabel: 'bags', form: 'Handles · hand-carried',
        description: 'A tote template carried by its handles, rather than a shoulder-strap variant. No opening, closure or capacity is assumed.',
        reasons: { 'hands-free': 'A different trade-off: handle carry occupies a hand, so it is not the hands-free starting direction.', reach: 'An alternative for keeping the bag in hand; check whether the actual closure suits your access routine.', handheld: 'Handle carry is the defining feature of this template, so it is the editor’s starting direction for this preference.' },
        check: 'Check handle construction, closure type, listed dimensions and whether hand carry suits your route.',
        avoid: 'Do not choose this direction when both hands need to stay free or you are relying on an unverified shoulder strap.',
      },
    ],
  },
  {
    id: 'layers',
    label: 'Flexible layers',
    question: 'What should your extra layer make easier?',
    description: 'Compare ways to put on and adjust a layer. Fabric, warmth and weather performance remain listing-level questions.',
    priorities: [
      { id: 'pull-on', label: 'Pull-on simplicity', order: ['hoodie', 'overshirt', 'jacket'], rule: 'Start with a pullover hoodie when you prefer a layer without a front opening. If a front opening is required, start with the overshirt instead.' },
      { id: 'front-adjustment', label: 'Open-front adjustment', order: ['overshirt', 'jacket', 'hoodie'], rule: 'Start with an overshirt for a shirt-style front opening. A light jacket is the alternative outer-layer form; the pullover does not open at the front.' },
      { id: 'outer-layer', label: 'Separate outer layer', order: ['jacket', 'overshirt', 'hoodie'], rule: 'Start with the light-jacket form when you want a distinct outer layer. This is a shape preference, not a claim of wind, rain or thermal protection.' },
    ],
    constraints: [
      { id: 'front-opening', label: 'Must open at front', kind: 'form', excludes: ['hoodie'], note: 'Excludes the pullover hoodie. The overshirt and jacket templates are defined with front openings.', reason: 'Its pullover form has no full front opening.' },
      { id: 'verified-weather-protection', label: 'Verified weather protection', kind: 'evidence', note: 'Requires evidence for the current item and the conditions you mean. No template has verified protection.', reason: 'Unknown: weather protection is not verified for any live listing. The name “light jacket” is not evidence of protection.' },
    ],
    options: [
      {
        id: 'hoodie', title: 'Pullover hoodie', category: 'hoodies,sweaters', categoryLabel: 'hoodies & sweaters', form: 'Hooded · pull-over form',
        description: 'A hooded layer without a full front opening. Fabric weight, stretch and warmth are deliberately unspecified.',
        reasons: { 'pull-on': 'Its pullover form matches the preference for a layer without front fastenings.', 'front-adjustment': 'A different trade-off: the pullover does not offer a full front opening for adjustment.', 'outer-layer': 'An alternative if a hooded pullover matters more than a separate, front-opening outer-layer shape.' },
        check: 'Check garment measurements, neck opening, fabric information and how it fits over your base layer.',
        avoid: 'Do not choose this direction if you need to open the whole front or remove the layer without pulling it overhead.',
      },
      {
        id: 'overshirt', title: 'Overshirt', category: 'shirts', categoryLabel: 'shirts', form: 'Shirt-style · front opening',
        description: 'A shirt-style layer defined here with a full front opening. Its name does not establish insulation or fabric thickness.',
        reasons: { 'pull-on': 'An alternative with front fastenings, and the fallback starting direction if a full front opening is required.', 'front-adjustment': 'The shirt-style front opening matches the preference for adjusting or removing a layer from the front.', 'outer-layer': 'An alternative if a shirt-style silhouette matters more than a distinct jacket form.' },
        check: 'Check the fastening, sleeve and chest measurements, fabric description and room over your intended base layer.',
        avoid: 'Do not choose this direction on the assumption that “overshirt” guarantees warmth, weather resistance or a particular fit.',
      },
      {
        id: 'jacket', title: 'Light jacket', category: 'jackets', categoryLabel: 'jackets', form: 'Outer-layer shape · front opening',
        description: 'A front-opening jacket template intended as a separate outer layer. “Light” is a style description here, not a measured weight.',
        reasons: { 'pull-on': 'An alternative for a separate front-opening layer, rather than the preferred pullover form.', 'front-adjustment': 'A front-opening alternative if you prefer a jacket shape to a shirt-style layer.', 'outer-layer': 'The separate jacket form matches this preference. Protection and warmth still require item-specific evidence.' },
        check: 'Check the closure, garment measurements, fabric and any evidence behind a weather-protection claim.',
        avoid: 'Do not choose this direction as rainwear or insulation unless the current listing substantiates the protection you need.',
      },
    ],
  },
  {
    id: 'shoes',
    label: 'One-pair days',
    question: 'Which footwear trade-off suits your routine?',
    description: 'Compare fastening and silhouette choices. These templates cannot establish personal comfort, fit, traction or waterproofing.',
    priorities: [
      { id: 'low-profile', label: 'Low-profile shape', order: ['lace-up', 'trainer', 'slip-on'], rule: 'Start with the low-profile lace-up for its pared-back silhouette. With no laces required, the slip-on is the remaining structural option.' },
      { id: 'cushioned-form', label: 'Cushioned-trainer form', order: ['trainer', 'lace-up', 'slip-on'], rule: 'Start with the cushioned-trainer archetype if that construction direction appeals. Cushioning is a design intent here, not tested comfort or impact performance.' },
      { id: 'step-in', label: 'No tying routine', order: ['slip-on', 'lace-up', 'trainer'], rule: 'Start with the slip-on to avoid a lace-tying routine. Check its hold and fit on the actual item rather than assuming easy entry means secure fit.' },
    ],
    constraints: [
      { id: 'no-laces', label: 'No laces', kind: 'form', excludes: ['lace-up', 'trainer'], note: 'Excludes both lace-up templates, including the conventional lace-fastened trainer used here.', reason: 'This template uses laces, which conflicts with “No laces”.' },
      { id: 'verified-waterproofing', label: 'Verified waterproofing', kind: 'evidence', note: 'Requires item-specific evidence. No waterproof construction or test result has been verified for these templates.', reason: 'Unknown: waterproofing is not verified for any live listing. Silhouette and category cannot establish waterproofing.' },
    ],
    options: [
      {
        id: 'lace-up', title: 'Low-profile lace-up', category: 'shoe', categoryLabel: 'shoes', form: 'Low-profile shape · laces',
        description: 'A low-profile lace-fastened shoe shape. A slim-looking outline does not establish flexibility, support or comfort.',
        reasons: { 'low-profile': 'Its low-profile silhouette matches the stated style preference; actual fit and underfoot feel remain unknown.', 'cushioned-form': 'An alternative if a pared-back shape matters more than the cushioned-trainer construction direction.', 'step-in': 'A different trade-off: the laces introduce a tying and adjustment routine.' },
        check: 'Check the size guidance, foot-shape fit, fastening and sole information on the current listing.',
        avoid: 'Do not choose this direction if laces are a hard limit or you are assuming a slim sole will suit your feet.',
      },
      {
        id: 'trainer', title: 'Cushioned trainer', category: 'shoe', categoryLabel: 'shoes', form: 'Trainer shape · laces',
        description: 'A conventional lace-fastened trainer archetype with cushioning as a design intent. No comfort or performance result is implied.',
        reasons: { 'low-profile': 'An alternative if you prefer a trainer construction direction over the low-profile outline.', 'cushioned-form': 'This is the matching construction direction, not a promise that the actual shoe will feel comfortable or suit an activity.', 'step-in': 'A different trade-off: this trainer template still uses laces.' },
        check: 'Check the actual construction, size guidance and intended use; verify any performance claim separately.',
        avoid: 'Do not choose this direction for a medical, sport or all-day comfort requirement on the basis of its category name.',
      },
      {
        id: 'slip-on', title: 'Slip-on', category: 'shoe', categoryLabel: 'shoes', form: 'Laceless · slip-on form',
        description: 'A laceless shoe shape. Its entry and hold depend on the actual upper, opening and fit, none of which is verified here.',
        reasons: { 'low-profile': 'A laceless alternative; it is the structural fallback if laces are excluded, not a guarantee of a low-profile fit.', 'cushioned-form': 'A different direction if avoiding laces matters more than the trainer archetype; cushioning remains unknown.', 'step-in': 'The absence of laces matches the preference for no tying routine. Secure hold still needs checking.' },
        check: 'Check opening design, heel hold, size guidance and the return terms if the fit does not work.',
        avoid: 'Do not choose this direction if you need lace-based adjustment or are relying on unverified waterproofing.',
      },
    ],
  },
];

export const defaultUseCase = 'carry';
