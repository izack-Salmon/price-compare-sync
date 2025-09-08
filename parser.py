import xml.etree.ElementTree as ET
import logging
from datetime import datetime
from decimal import Decimal, InvalidOperation

logger = logging.getLogger(__name__)

class IsraeliXMLParser:
    def __init__(self):
        self.stores_parsed = 0
        self.products_parsed = 0
        self.promos_parsed = 0
        self.errors = []
    
    def parse_stores_xml(self, xml_file_path, chain_name):
        """
        Parse stores XML file following Israeli retail data format
        Returns list of store dictionaries
        """
        stores = []
        self.stores_parsed = 0
        
        try:
            tree = ET.parse(xml_file_path)
            root = tree.getroot()
            
            logger.info(f"Parsing stores XML for {chain_name}, root element: {root.tag}")
            
            # Common XML structures for Israeli supermarket chains
            store_elements = (
                root.findall('.//Store') or 
                root.findall('.//STORE') or 
                root.findall('.//store') or
                root.findall('.//Stores/Store') or
                root.findall('.//STORES/STORE')
            )
            
            for store_elem in store_elements:
                try:
                    store_data = self._extract_store_data(store_elem, chain_name)
                    if store_data:
                        stores.append(store_data)
                        self.stores_parsed += 1
                        
                except Exception as e:
                    error_msg = f"Error parsing store element: {e}"
                    logger.warning(error_msg)
                    self.errors.append(error_msg)
            
            logger.info(f"Successfully parsed {self.stores_parsed} stores for {chain_name}")
            
        except Exception as e:
            error_msg = f"Error parsing stores XML file {xml_file_path}: {e}"
            logger.error(error_msg)
            self.errors.append(error_msg)
        
        return stores
    
    def _extract_store_data(self, store_elem, chain_name):
        """Extract store data from XML element"""
        try:
            # Common field mappings for Israeli chains
            store_data = {
                'chain_name': chain_name,
                'store_id': self._get_text_value(store_elem, [
                    'StoreId', 'STOREID', 'store_id', 'ID', 'Id'
                ]),
                'store_name': self._get_text_value(store_elem, [
                    'StoreName', 'STORENAME', 'store_name', 'Name'
                ]),
                'store_name_hebrew': self._get_text_value(store_elem, [
                    'StoreNameHeb', 'STORENAMEHEB', 'store_name_hebrew', 'NameHeb'
                ]),
                'address': self._get_text_value(store_elem, [
                    'Address', 'ADDRESS', 'address'
                ]),
                'address_hebrew': self._get_text_value(store_elem, [
                    'AddressHeb', 'ADDRESSHEB', 'address_hebrew'
                ]),
                'city': self._get_text_value(store_elem, [
                    'City', 'CITY', 'city'
                ]),
                'city_hebrew': self._get_text_value(store_elem, [
                    'CityHeb', 'CITYHEB', 'city_hebrew'
                ]),
                'zip_code': self._get_text_value(store_elem, [
                    'ZipCode', 'ZIPCODE', 'zip_code', 'PostalCode'
                ]),
                'phone': self._get_text_value(store_elem, [
                    'Phone', 'PHONE', 'phone', 'PhoneNumber'
                ])
            }
            
            # Validate required fields
            if not store_data['store_id']:
                logger.warning(f"Store missing required store_id in chain {chain_name}")
                return None
                
            return store_data
            
        except Exception as e:
            logger.error(f"Error extracting store data: {e}")
            return None
    
    def parse_products_xml(self, xml_file_path, chain_name):
        """
        Parse products/prices XML file
        Returns list of product dictionaries
        """
        products = []
        self.products_parsed = 0
        
        try:
            tree = ET.parse(xml_file_path)
            root = tree.getroot()
            
            logger.info(f"Parsing products XML for {chain_name}, root element: {root.tag}")
            
            # Common XML structures for Israeli supermarket products
            product_elements = (
                root.findall('.//Product') or 
                root.findall('.//PRODUCT') or 
                root.findall('.//product') or
                root.findall('.//Item') or
                root.findall('.//ITEM') or
                root.findall('.//Items/Item') or
                root.findall('.//Products/Product')
            )
            
            for product_elem in product_elements:
                try:
                    product_data = self._extract_product_data(product_elem, chain_name)
                    if product_data:
                        products.append(product_data)
                        self.products_parsed += 1
                        
                except Exception as e:
                    error_msg = f"Error parsing product element: {e}"
                    logger.warning(error_msg)
                    self.errors.append(error_msg)
            
            logger.info(f"Successfully parsed {self.products_parsed} products for {chain_name}")
            
        except Exception as e:
            error_msg = f"Error parsing products XML file {xml_file_path}: {e}"
            logger.error(error_msg)
            self.errors.append(error_msg)
        
        return products
    
    def _extract_product_data(self, product_elem, chain_name):
        """Extract product data from XML element"""
        try:
            product_data = {
                'item_code': self._get_text_value(product_elem, [
                    'ItemCode', 'ITEMCODE', 'item_code', 'Code', 'ProductCode'
                ]),
                'item_type': self._get_text_value(product_elem, [
                    'ItemType', 'ITEMTYPE', 'item_type', 'Type'
                ]),
                'item_name': self._get_text_value(product_elem, [
                    'ItemName', 'ITEMNAME', 'item_name', 'Name', 'ProductName'
                ]),
                'item_name_hebrew': self._get_text_value(product_elem, [
                    'ItemNameHeb', 'ITEMNAMEHEB', 'item_name_hebrew', 'NameHeb'
                ]),
                'manufacturer_name': self._get_text_value(product_elem, [
                    'ManufacturerName', 'MANUFACTURERNAME', 'manufacturer_name', 'Manufacturer'
                ]),
                'manufacturer_name_hebrew': self._get_text_value(product_elem, [
                    'ManufacturerNameHeb', 'MANUFACTURERNAMEHEB', 'manufacturer_name_hebrew'
                ]),
                'manufacture_country': self._get_text_value(product_elem, [
                    'ManufactureCountry', 'MANUFACTURECOUNTRY', 'manufacture_country', 'Country'
                ]),
                'manufacture_country_hebrew': self._get_text_value(product_elem, [
                    'ManufactureCountryHeb', 'MANUFACTURECOUNTRYHEB', 'manufacture_country_hebrew'
                ]),
                'unit_qty': self._get_text_value(product_elem, [
                    'UnitQty', 'UNITQTY', 'unit_qty', 'UnitQuantity'
                ]),
                'quantity': self._get_decimal_value(product_elem, [
                    'Quantity', 'QUANTITY', 'quantity', 'Qty'
                ]),
                'unit_of_measure': self._get_text_value(product_elem, [
                    'UnitOfMeasure', 'UNITOFMEASURE', 'unit_of_measure', 'Unit'
                ]),
                'unit_of_measure_hebrew': self._get_text_value(product_elem, [
                    'UnitOfMeasureHeb', 'UNITOFMEASUREHEB', 'unit_of_measure_hebrew'
                ]),
                'price': self._get_decimal_value(product_elem, [
                    'Price', 'PRICE', 'price', 'ItemPrice'
                ]),
                'unit_price': self._get_decimal_value(product_elem, [
                    'UnitPrice', 'UNITPRICE', 'unit_price'
                ]),
                'currency': 'ILS',  # Default for Israeli data
                'chain_name': chain_name
            }
            
            # Validate required fields
            if not product_data['item_code'] or not product_data['price']:
                logger.warning(f"Product missing required fields (item_code or price) in chain {chain_name}")
                return None
            
            return product_data
            
        except Exception as e:
            logger.error(f"Error extracting product data: {e}")
            return None
    
    def parse_promos_xml(self, xml_file_path, chain_name):
        """
        Parse promotions XML file
        Returns list of promotion dictionaries
        """
        promos = []
        self.promos_parsed = 0
        
        try:
            tree = ET.parse(xml_file_path)
            root = tree.getroot()
            
            logger.info(f"Parsing promos XML for {chain_name}, root element: {root.tag}")
            
            # Common XML structures for promotions
            promo_elements = (
                root.findall('.//Promotion') or 
                root.findall('.//PROMOTION') or 
                root.findall('.//promotion') or
                root.findall('.//Promo') or
                root.findall('.//PROMO') or
                root.findall('.//Promotions/Promotion')
            )
            
            for promo_elem in promo_elements:
                try:
                    promo_data = self._extract_promo_data(promo_elem, chain_name)
                    if promo_data:
                        promos.append(promo_data)
                        self.promos_parsed += 1
                        
                except Exception as e:
                    error_msg = f"Error parsing promo element: {e}"
                    logger.warning(error_msg)
                    self.errors.append(error_msg)
            
            logger.info(f"Successfully parsed {self.promos_parsed} promos for {chain_name}")
            
        except Exception as e:
            error_msg = f"Error parsing promos XML file {xml_file_path}: {e}"
            logger.error(error_msg)
            self.errors.append(error_msg)
        
        return promos
    
    def _extract_promo_data(self, promo_elem, chain_name):
        """Extract promotion data from XML element"""
        try:
            promo_data = {
                'promotion_id': self._get_text_value(promo_elem, [
                    'PromotionId', 'PROMOTIONID', 'promotion_id', 'Id'
                ]),
                'promotion_description': self._get_text_value(promo_elem, [
                    'PromotionDescription', 'PROMOTIONDESCRIPTION', 'promotion_description', 'Description'
                ]),
                'promotion_description_hebrew': self._get_text_value(promo_elem, [
                    'PromotionDescriptionHeb', 'PROMOTIONDESCRIPTIONHEB', 'promotion_description_hebrew'
                ]),
                'promotion_start_date': self._get_date_value(promo_elem, [
                    'PromotionStartDate', 'PROMOTIONSTARTDATE', 'promotion_start_date', 'StartDate'
                ]),
                'promotion_start_hour': self._get_text_value(promo_elem, [
                    'PromotionStartHour', 'PROMOTIONSTARTHOUR', 'promotion_start_hour', 'StartHour'
                ]),
                'promotion_end_date': self._get_date_value(promo_elem, [
                    'PromotionEndDate', 'PROMOTIONENDDATE', 'promotion_end_date', 'EndDate'
                ]),
                'promotion_end_hour': self._get_text_value(promo_elem, [
                    'PromotionEndHour', 'PROMOTIONENDHOUR', 'promotion_end_hour', 'EndHour'
                ]),
                'discount_rate': self._get_decimal_value(promo_elem, [
                    'DiscountRate', 'DISCOUNTRATE', 'discount_rate', 'Discount'
                ]),
                'discount_type': self._get_text_value(promo_elem, [
                    'DiscountType', 'DISCOUNTTYPE', 'discount_type'
                ]),
                'reward_type': self._get_text_value(promo_elem, [
                    'RewardType', 'REWARDTYPE', 'reward_type'
                ]),
                'is_weighted_promotion': self._get_boolean_value(promo_elem, [
                    'IsWeightedPromotion', 'ISWEIGHTEDPROMOTION', 'is_weighted_promotion'
                ]),
                'min_qty': self._get_decimal_value(promo_elem, [
                    'MinQty', 'MINQTY', 'min_qty', 'MinimumQuantity'
                ]),
                'min_purchase_amnt': self._get_decimal_value(promo_elem, [
                    'MinPurchaseAmnt', 'MINPURCHASEAMNT', 'min_purchase_amnt', 'MinimumPurchase'
                ]),
                'min_no_of_item_offered': self._get_decimal_value(promo_elem, [
                    'MinNoOfItemOffered', 'MINNOOFITEMOFFERED', 'min_no_of_item_offered'
                ]),
                'price_update_date': self._get_datetime_value(promo_elem, [
                    'PriceUpdateDate', 'PRICEUPDATEDATE', 'price_update_date', 'UpdateDate'
                ])
            }
            
            # Validate required fields
            if not promo_data['promotion_id']:
                logger.warning(f"Promotion missing required promotion_id in chain {chain_name}")
                return None
                
            return promo_data
            
        except Exception as e:
            logger.error(f"Error extracting promo data: {e}")
            return None
    
    def _get_text_value(self, element, field_names):
        """Get text value from XML element trying multiple field name variations"""
        for field_name in field_names:
            field_elem = element.find(field_name)
            if field_elem is not None and field_elem.text:
                return field_elem.text.strip()
        return None
    
    def _get_decimal_value(self, element, field_names):
        """Get decimal value from XML element"""
        text_value = self._get_text_value(element, field_names)
        if text_value:
            try:
                return Decimal(text_value.replace(',', ''))
            except (InvalidOperation, ValueError) as e:
                logger.warning(f"Could not convert '{text_value}' to decimal: {e}")
        return None
    
    def _get_boolean_value(self, element, field_names):
        """Get boolean value from XML element"""
        text_value = self._get_text_value(element, field_names)
        if text_value:
            return text_value.lower() in ('true', '1', 'yes', 'y')
        return False
    
    def _get_date_value(self, element, field_names):
        """Get date value from XML element"""
        text_value = self._get_text_value(element, field_names)
        if text_value:
            try:
                # Try common Israeli date formats
                for date_format in ['%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y']:
                    try:
                        return datetime.strptime(text_value, date_format).date()
                    except ValueError:
                        continue
            except Exception as e:
                logger.warning(f"Could not parse date '{text_value}': {e}")
        return None
    
    def _get_datetime_value(self, element, field_names):
        """Get datetime value from XML element"""
        text_value = self._get_text_value(element, field_names)
        if text_value:
            try:
                # Try common datetime formats
                for datetime_format in ['%Y-%m-%d %H:%M:%S', '%Y-%m-%dT%H:%M:%S', '%d/%m/%Y %H:%M:%S']:
                    try:
                        return datetime.strptime(text_value, datetime_format)
                    except ValueError:
                        continue
            except Exception as e:
                logger.warning(f"Could not parse datetime '{text_value}': {e}")
        return None
    
    def get_parsing_summary(self):
        """Get summary of parsing results"""
        return {
            'stores_parsed': self.stores_parsed,
            'products_parsed': self.products_parsed,
            'promos_parsed': self.promos_parsed,
            'total_errors': len(self.errors),
            'errors': self.errors
        }