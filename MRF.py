import re
import sys
import json
import pandas as pd

'''
set important columns, can be changed to grab different data
'''
DATA_COLUMNS = [
    'description',
    'code|1',
    'code|1|type',
    'code|2',
    'code|2|type',
    'code|4',
    'code|4|type', 'billing_class', 'setting',
    'drug_unit_of_measurement',
    'drug_type_of_measurement',
    'standard_charge|gross',
    'standard_charge|discounted_cash',
    'payer_name',
    'plan_name',
    'modifiers',
    'standard_charge|negotiated_dollar',
    'standard_charge|methodology',
    'additional_generic_notes'
]

class MrfParser:
    '''
    Parses data from a medical transparency data CSV into uniform json
    '''
    def __init__(self, csv_file_name: str):
        '''
        Initializes a new MrfParser

        Args:
            csv_file_name (string)
        '''
        self._result = self._parse(csv_file_name)

    ### PUBLIC METHODS
    def write_result_to_file(self, output_file):
        '''
        Writes parsed data to file in pretty JSON format

        Args:
            output_file (string): name of the output file
        '''
        json_string = json.dumps(self._result, indent=2)
        with open(output_file, 'w') as f:
            f.write(json_string)

    def get_result(self):
        '''
        Gets the output of the parser

        Returns:
            dict: parsed data
        '''
        return self._result

    ### PRIVATE HELPER METHODS
    def _parse(self, csv_file_name):
        raw_data = self._parse_mrf_csv_to_dict(csv_file_name)
        normalized_data = self._normalize_dictionary(raw_data)
        return normalized_data

    def _normalize_dictionary(self, input_dict):
        columns = DATA_COLUMNS.copy()
        codeOneIndx = columns.index('code|1')
        del columns[codeOneIndx] 

        res = dict()
        mayoFormatted = len(columns) == len(input_dict)
        if mayoFormatted:
            res = self._normalize_mayo_format(input_dict)
        else:  # flag format
            res = self._normalize_flag_format(input_dict)
        
        return res

    def _normalize_flag_format(self, input_dict):
        entry_data = dict()
        for entry in input_dict:
            treatmentCode = entry['code|1']
            entry_data[treatmentCode] = entry
        return entry_data

    def _normalize_mayo_format(self, input_dict):
        # remove name from clomns
        entry_data = dict()
        for entry in input_dict:
            treatment_code = entry['code|1']

            # form new payer row from raw payer data
            raw_payer_name = entry.pop('payer_name')
            payer_name = self._trim_before_underscore(raw_payer_name)
            plan_name = entry.pop('plan_name')
            payer_cost_row_name = f'standard_charge|{payer_name}|{plan_name}|negotiated_dollar'
            negotiated_price = entry.pop('standard_charge|negotiated_dollar')

            # create entry in dictionary with new payer price
            entry[payer_cost_row_name] = negotiated_price

            # initialize treatement entry and put payer data into final dict
            if treatment_code not in entry_data:
                entry_data[treatment_code] = entry  # initialize as first entry
            else: # add to existing entry
                entry_data[treatment_code][payer_cost_row_name] = negotiated_price

        return entry_data

    def _parse_mrf_csv_to_dict(self, csv_file_name):
        flag_format_pattern = r'.*negotiated_dollar.*'
        df = pd.read_csv(csv_file_name, header=2, low_memory=False, 
                         usecols=lambda x: x in DATA_COLUMNS or bool(re.search(flag_format_pattern, x)))

        df.dropna(subset=['code|1'], inplace=True)
        df['code|1'] = df['code|1'].replace('', None)

        json_string = df.to_json(orient='records', indent=2)
        return json.loads(json_string)

    def _trim_before_underscore(self, input_string: str):
        underscore_index = input_string.index('_')
        return input_string[underscore_index+1:]

if __name__ == '__main__':
    if len(sys.argv) < 3:
        print('Usage: python MrfParser.py {input file} {output file}')
        sys.exit(0)

    parser = MrfParser(sys.argv[1])
    parser.write_result_to_file(sys.argv[2])

    sys.exit(1)

